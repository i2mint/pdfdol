"""Epub to PDF without Calibre, for epubs that are pages of images.

Music scores, comics and scanned books often ship as an epub whose XHTML files each wrap
one full-resolution page image. Calibre's ``ebook-convert`` reflows such a book, and
PyMuPDF's ``convert_to_pdf`` cuts the images across page breaks. This module reads the
book's *structure* instead: the OPF spine gives the reading order, each spine document
names its image(s), and every image becomes one PDF page at its native pixel size. The
table of contents (EPUB 3 ``nav`` or EPUB 2 ``ncx``) becomes the PDF outline.

- :func:`epub_images_to_pdf` — the conversion: ``path or bytes -> PDF bytes``.
- :func:`is_image_epub` — whether an epub is mostly page images (a cheap check).
- :func:`epub_to_pdf` — the image route when the epub is image-based, else Calibre.

Needs nothing beyond pdfdol's own dependencies (reportlab embeds a JPEG as is, and
Pillow, which reportlab brings, decodes the rest). ``backend="img2pdf"`` (the ``epub``
extra) is the lossless alternative for every format; ``"auto"`` uses it when installed.

>>> _resolve("OEBPS/text/p1.xhtml", "../images/p%201.png")
'OEBPS/images/p 1.png'
"""

from __future__ import annotations

import io
import posixpath
import zipfile
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable, Literal, Optional, Union
from urllib.parse import unquote
from xml.etree import ElementTree as ET

Source = Union[str, Path, bytes, bytearray]
Backend = Literal["auto", "img2pdf", "reportlab"]

#: PDF points per inch; an image without its own resolution is laid out at this many
#: pixels per inch, so one pixel is one point.
POINTS_PER_INCH = 72.0
#: Epub media types that are spine documents (as opposed to images or styles).
DOCUMENT_TYPES = frozenset({"application/xhtml+xml", "text/html", "application/x-dtbook+xml"})
#: A spine document with more than this many characters of text is a *text* page.
DFLT_MAX_PAGE_TEXT_CHARS = 200
#: An epub is image-based when at most this share of its pages are text pages.
DFLT_MAX_TEXT_FRACTION = 0.1

_CONTAINER = "META-INF/container.xml"


@dataclass
class ImagePage:
    """One image page: where it is in the zip, the document that names it."""

    path: str
    document: str


@dataclass
class EpubLayout:
    """What the epub's structure says: its image pages and its contents."""

    pages: list[ImagePage] = field(default_factory=list)
    #: ``(depth, title, document path)``; depth 0 is a top-level entry
    toc: list[tuple[int, str, str]] = field(default_factory=list)
    #: spine document path -> index of the first image page it holds
    first_page_of: dict[str, int] = field(default_factory=dict)
    n_documents: int = 0
    n_text_documents: int = 0


def _resolve(base_file: str, href: str) -> str:
    """The zip path *href* names, relative to the file *base_file* (no fragment).

    >>> _resolve("a/b.xhtml", "c.png#x")
    'a/c.png'
    """
    href = unquote(href.split("#", 1)[0])
    return posixpath.normpath(posixpath.join(posixpath.dirname(base_file), href))


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


class _DocScan(HTMLParser):
    """Image references (``img`` and svg ``image``) and the amount of text in a document."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.images: list[str] = []
        self.text_chars = 0
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "img" and a.get("src"):
            self.images.append(a["src"])
        elif tag == "image":
            ref = a.get("xlink:href") or a.get("href")
            if ref:
                self.images.append(ref)
        elif tag in ("script", "style"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.text_chars += len(data.strip())


class _NavScan(HTMLParser):
    """The EPUB 3 ``<nav epub:type="toc">`` as ``(depth, title, href)``."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.entries: list[tuple[int, str, str]] = []
        self._in_toc = 0
        self._depth = -1
        self._href: Optional[str] = None
        self._text: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "nav" and "toc" in (a.get("epub:type") or a.get("type") or "").split():
            self._in_toc = 1
        elif self._in_toc and tag == "ol":
            self._depth += 1
        elif self._in_toc and tag == "a" and a.get("href") is not None:
            self._href, self._text = a["href"], []

    def handle_endtag(self, tag):
        if tag == "nav" and self._in_toc:
            self._in_toc = 0
        elif self._in_toc and tag == "ol":
            self._depth -= 1
        elif self._in_toc and tag == "a" and self._href is not None:
            title = " ".join("".join(self._text).split())
            self.entries.append((self._depth, title, self._href))
            self._href = None

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)


def _read_xml(zf: zipfile.ZipFile, name: str) -> ET.Element:
    return ET.fromstring(zf.read(name))


def _opf_path(zf: zipfile.ZipFile) -> str:
    root = _read_xml(zf, _CONTAINER)
    for el in root.iter():
        if _local(el.tag) == "rootfile" and el.get("full-path"):
            return unquote(el.get("full-path"))
    raise ValueError("not an epub: META-INF/container.xml names no package document")


def _ncx_entries(zf, ncx_path: str) -> list[tuple[int, str, str]]:
    entries: list[tuple[int, str, str]] = []

    def walk(el, depth):
        for child in el:
            if _local(child.tag) != "navPoint":
                continue
            title = src = ""
            for sub in child:
                if _local(sub.tag) == "navLabel":
                    title = " ".join("".join(sub.itertext()).split())
                elif _local(sub.tag) == "content":
                    src = sub.get("src", "")
            if src:
                entries.append((depth, title, src))
            walk(child, depth + 1)

    for el in _read_xml(zf, ncx_path).iter():
        if _local(el.tag) == "navMap":
            walk(el, 0)
    return entries


def read_layout(source: Source) -> EpubLayout:
    """Read an epub's spine, image pages and table of contents (no image is decoded)."""
    with _open_zip(source) as zf:
        return _read_layout(zf)


def _read_layout(zf: zipfile.ZipFile) -> EpubLayout:
    opf = _opf_path(zf)
    root = _read_xml(zf, opf)
    manifest: dict[str, dict] = {}
    spine: list[str] = []
    ncx_id = None
    for el in root.iter():
        name = _local(el.tag)
        if name == "item" and el.get("id") and el.get("href"):
            manifest[el.get("id")] = {
                "path": _resolve(opf, el.get("href")),
                "type": el.get("media-type", ""),
                "properties": (el.get("properties") or "").split(),
            }
        elif name == "itemref" and el.get("idref"):
            spine.append(el.get("idref"))
        elif name == "spine":
            ncx_id = el.get("toc")

    layout = EpubLayout()
    first_page_of = layout.first_page_of
    names = set(zf.namelist())
    for idref in spine:
        item = manifest.get(idref)
        if item is None or item["path"] not in names:
            continue
        if item["type"].startswith("image/"):  # a spine entry that is the image itself
            first_page_of.setdefault(item["path"], len(layout.pages))
            layout.pages.append(ImagePage(item["path"], item["path"]))
            continue
        if item["type"] not in DOCUMENT_TYPES:
            continue
        scan = _DocScan()
        scan.feed(zf.read(item["path"]).decode("utf-8", errors="replace"))
        scan.close()
        layout.n_documents += 1
        if scan.text_chars > DFLT_MAX_PAGE_TEXT_CHARS:
            layout.n_text_documents += 1
        images = [_resolve(item["path"], ref) for ref in scan.images]
        images = [p for p in images if p in names]
        if images:
            first_page_of.setdefault(item["path"], len(layout.pages))
        layout.pages.extend(ImagePage(p, item["path"]) for p in images)

    nav = next((m for m in manifest.values() if "nav" in m["properties"]), None)
    ncx = manifest.get(ncx_id) if ncx_id else None
    entries: list[tuple[int, str, str]] = []
    if nav is not None and nav["path"] in names:
        parser = _NavScan()
        parser.feed(zf.read(nav["path"]).decode("utf-8", errors="replace"))
        entries = [(d, t, _resolve(nav["path"], h)) for d, t, h in parser.entries]
    elif ncx is not None and ncx["path"] in names:
        entries = [
            (d, t, _resolve(ncx["path"], h)) for d, t, h in _ncx_entries(zf, ncx["path"])
        ]
    layout.toc = [(d, t, doc) for d, t, doc in entries if doc in first_page_of]
    return layout


def _open_zip(source: Source) -> zipfile.ZipFile:
    if isinstance(source, (bytes, bytearray)):
        return zipfile.ZipFile(io.BytesIO(bytes(source)))
    return zipfile.ZipFile(source)


def is_image_epub(
    source: Source,
    *,
    max_text_fraction: float = DFLT_MAX_TEXT_FRACTION,
) -> bool:
    """Whether *source* (path or bytes) is a book of page images rather than text.

    True when it has image pages and at most *max_text_fraction* of its spine documents
    hold more than :data:`DFLT_MAX_PAGE_TEXT_CHARS` characters of text.
    """
    try:
        layout = read_layout(source)
    except (zipfile.BadZipFile, KeyError, ValueError, ET.ParseError):
        return False
    if not layout.pages or not layout.n_documents:
        return bool(layout.pages)
    return layout.n_text_documents / layout.n_documents <= max_text_fraction


def _page_size(data: bytes, dpi: Optional[float]):
    """``(width_pt, height_pt)`` of an image at *dpi* (its own resolution when None)."""
    from PIL import Image

    with Image.open(io.BytesIO(data)) as im:
        w, h = im.size
        own = im.info.get("dpi")
    res = dpi or (own[0] if own and own[0] else POINTS_PER_INCH)
    return w * POINTS_PER_INCH / res, h * POINTS_PER_INCH / res


def _pages_via_reportlab(images: Iterable[bytes], dpi: Optional[float]) -> bytes:
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen.canvas import Canvas

    out = io.BytesIO()
    canvas = Canvas(out, pageCompression=1)
    for data in images:
        width, height = _page_size(data, dpi)
        canvas.setPageSize((width, height))
        canvas.drawImage(ImageReader(io.BytesIO(data)), 0, 0, width, height)
        canvas.showPage()
    canvas.save()
    return out.getvalue()


def _pages_via_img2pdf(images: Iterable[bytes], dpi: Optional[float]) -> bytes:
    import img2pdf

    options = {}
    if dpi:
        options["layout_fun"] = img2pdf.get_fixed_dpi_layout_fun((dpi, dpi))
    return img2pdf.convert(list(images), **options)


def _has_img2pdf() -> bool:
    try:
        import img2pdf  # noqa: F401
    except ImportError:
        return False
    return True


def _add_outline(pdf: bytes, layout: EpubLayout) -> bytes:
    import pypdf

    reader = pypdf.PdfReader(io.BytesIO(pdf))
    writer = pypdf.PdfWriter(clone_from=reader)
    first = layout.first_page_of
    parents: list[tuple[int, object]] = []  # (depth, outline item)
    for depth, title, doc in layout.toc:
        while parents and parents[-1][0] >= depth:
            parents.pop()
        parent = parents[-1][1] if parents else None
        item = writer.add_outline_item(title=title or "-", page_number=first[doc], parent=parent)
        parents.append((depth, item))
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def epub_images_to_pdf(
    source: Source,
    *,
    outline: bool = True,
    backend: Backend = "auto",
    dpi: Optional[float] = None,
) -> bytes:
    """An image-based epub (path or bytes) as PDF bytes: one image per page, in spine order.

    Args:
        source: A path to the ``.epub`` or its bytes.
        outline: Carry the epub's table of contents (EPUB 3 ``nav``, else EPUB 2 ``ncx``)
            over as the PDF outline; entries that name no image page are left out.
        backend: ``"reportlab"`` (a pdfdol dependency; embeds a JPEG untouched, re-encodes
            other formats losslessly), ``"img2pdf"`` (the ``epub`` extra; embeds every
            format untouched), or ``"auto"``: img2pdf when installed, else reportlab.
        dpi: Lay pages out at this resolution. Default: each image's own, else 72
            (one pixel is one point), so a page is its image at native size.

    Raises:
        ValueError: when the epub holds no image pages (use Calibre for a text book).
    """
    if backend not in ("auto", "img2pdf", "reportlab"):
        raise ValueError(f"backend must be 'auto', 'img2pdf' or 'reportlab', not {backend!r}")
    with _open_zip(source) as zf:
        layout = _read_layout(zf)
        if not layout.pages:
            raise ValueError(
                "this epub has no page images in its spine; it is a text book "
                "(ebook_convert_to_pdf, which needs Calibre, can reflow it)"
            )
        images = [zf.read(page.path) for page in layout.pages]
    if backend == "auto":
        backend = "img2pdf" if _has_img2pdf() else "reportlab"
    build = _pages_via_img2pdf if backend == "img2pdf" else _pages_via_reportlab
    pdf = build(images, dpi)
    return _add_outline(pdf, layout) if outline and layout.toc else pdf


def epub_to_pdf(source: Source, **image_options) -> bytes:
    """PDF bytes for an epub: pages of images through :func:`epub_images_to_pdf`, any
    other epub through Calibre's ``ebook-convert`` (:func:`pdfdol.tools.ebook_convert_to_pdf`)."""
    if is_image_epub(source):
        return epub_images_to_pdf(source, **image_options)
    from pdfdol.tools import ebook_convert_to_pdf

    if isinstance(source, (bytes, bytearray)):
        return ebook_convert_to_pdf(source, extension=".epub")
    return ebook_convert_to_pdf(str(source), extension=".epub")


__all__ = [
    "EpubLayout",
    "ImagePage",
    "epub_images_to_pdf",
    "epub_to_pdf",
    "is_image_epub",
    "read_layout",
]
