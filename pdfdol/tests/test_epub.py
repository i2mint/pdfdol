"""Epub of page images to PDF: spine order, native size, outline, backends, routing."""

import io
import zipfile

import pypdf
import pytest

from pdfdol import epub as ep

PIL = pytest.importorskip("PIL.Image")

SIZES = [(120, 200), (130, 210), (140, 220), (150, 230)]  # one distinct size per page

CONTAINER = """<?xml version="1.0"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>"""


def _image(size, fmt):
    buf = io.BytesIO()
    PIL.new("RGB", size, (size[0] % 255, 80, 160)).save(buf, format=fmt)
    return buf.getvalue()


def _page(img, *, svg=False):
    body = (
        f'<svg xmlns:xlink="http://www.w3.org/1999/xlink"><image xlink:href="{img}"/></svg>'
        if svg
        else f'<img src="{img}" alt=""/>'
    )
    return f'<html xmlns="http://www.w3.org/1999/xhtml"><body>{body}</body></html>'


def make_epub(*, toc="nav", text_pages=0, spine_order=None, formats=("PNG", "JPEG", "PNG", "JPEG")):
    """A small epub: four pages (xhtml -> image), a cover with text, a toc, in a subfolder."""
    files = {
        "mimetype": "application/epub+zip",
        _CONTAINER_PATH: CONTAINER,
    }
    manifest, spine = [], []
    for i, (size, fmt) in enumerate(zip(SIZES, formats)):
        ext = "png" if fmt == "PNG" else "jpg"
        files[f"OEBPS/images/p {i}.{ext}"] = _image(size, fmt)
        files[f"OEBPS/text/page{i}.xhtml"] = _page(f"../images/p%20{i}.{ext}", svg=(i == 2))
        manifest.append(f'<item id="p{i}" href="text/page{i}.xhtml" media-type="application/xhtml+xml"/>')
        mt = "image/png" if fmt == "PNG" else "image/jpeg"
        manifest.append(f'<item id="i{i}" href="images/p%20{i}.{ext}" media-type="{mt}"/>')
        spine.append(f'<itemref idref="p{i}"/>')
    for j in range(text_pages):
        files[f"OEBPS/text/prose{j}.xhtml"] = "<html><body><p>" + "word " * 200 + "</p></body></html>"
        manifest.append(f'<item id="t{j}" href="text/prose{j}.xhtml" media-type="application/xhtml+xml"/>')
        spine.append(f'<itemref idref="t{j}"/>')
    if spine_order:
        spine = [f'<itemref idref="p{i}"/>' for i in spine_order]
    toc_attr = ""
    if toc == "nav":
        files["OEBPS/nav.xhtml"] = (
            '<html xmlns:epub="http://www.idpf.org/2007/ops"><body>'
            '<nav epub:type="toc"><ol>'
            '<li><a href="text/page0.xhtml">Part I</a><ol>'
            '<li><a href="text/page1.xhtml#s">Section &amp; one</a></li></ol></li>'
            '<li><a href="text/page2.xhtml">Part II</a></li>'
            '<li><a href="text/missing.xhtml">Gone</a></li>'
            "</ol></nav></body></html>"
        )
        manifest.append('<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>')
    elif toc == "ncx":
        files["OEBPS/toc.ncx"] = (
            '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/"><navMap>'
            '<navPoint id="a"><navLabel><text>Part I</text></navLabel><content src="text/page0.xhtml"/>'
            '<navPoint id="b"><navLabel><text>Section one</text></navLabel><content src="text/page1.xhtml#s"/></navPoint>'
            "</navPoint>"
            '<navPoint id="c"><navLabel><text>Part II</text></navLabel><content src="text/page2.xhtml"/></navPoint>'
            "</navMap></ncx>"
        )
        manifest.append('<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>')
        toc_attr = ' toc="ncx"'
    files["OEBPS/content.opf"] = (
        '<package xmlns="http://www.idpf.org/2007/opf" version="3.0"><manifest>'
        + "".join(manifest)
        + f"</manifest><spine{toc_attr}>"
        + "".join(spine)
        + "</spine></package>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return buf.getvalue()


_CONTAINER_PATH = "META-INF/container.xml"


def _pages(pdf):
    return pypdf.PdfReader(io.BytesIO(pdf)).pages


def _titles(pdf):
    reader = pypdf.PdfReader(io.BytesIO(pdf))

    def walk(items, depth=0):
        for it in items:
            if isinstance(it, list):
                yield from walk(it, depth + 1)
            else:
                yield depth, it.title, reader.get_destination_page_number(it)

    return list(walk(reader.outline))


BACKENDS = ["reportlab"] + (["img2pdf"] if ep._has_img2pdf() else [])


@pytest.mark.parametrize("backend", BACKENDS)
@pytest.mark.parametrize("toc", ["nav", "ncx"])
def test_one_image_per_page_in_spine_order_at_native_size(toc, backend):
    pdf = ep.epub_images_to_pdf(make_epub(toc=toc), backend=backend, dpi=72)
    pages = _pages(pdf)
    sizes = [(round(float(p.mediabox.width)), round(float(p.mediabox.height))) for p in pages]
    assert sizes == SIZES  # at 72 dpi a pixel is a point: the page is its image


def test_without_dpi_reportlab_uses_pixels_as_points():
    pdf = ep.epub_images_to_pdf(make_epub(toc=None), backend="reportlab")
    assert [(round(float(p.mediabox.width)), round(float(p.mediabox.height))) for p in _pages(pdf)] == SIZES


def test_spine_order_wins_over_manifest_order():
    pdf = ep.epub_images_to_pdf(make_epub(toc=None, spine_order=[3, 1, 0, 2]), dpi=72)
    assert [round(float(p.mediabox.width)) for p in _pages(pdf)] == [150, 130, 120, 140]


@pytest.mark.parametrize("toc", ["nav", "ncx"])
def test_the_table_of_contents_becomes_the_outline(toc):
    pdf = ep.epub_images_to_pdf(make_epub(toc=toc))
    got = _titles(pdf)
    assert got[:3] == [(0, "Part I", 0), (1, "Section one" if toc == "ncx" else "Section & one", 1), (0, "Part II", 2)]
    assert len(got) == 3  # the entry naming a missing document is dropped


def test_outline_off_and_no_toc():
    assert not pypdf.PdfReader(io.BytesIO(ep.epub_images_to_pdf(make_epub(), outline=False))).outline
    assert not pypdf.PdfReader(io.BytesIO(ep.epub_images_to_pdf(make_epub(toc=None)))).outline


def test_dpi_scales_the_page():
    pdf = ep.epub_images_to_pdf(make_epub(toc=None), backend="reportlab", dpi=144)
    assert round(float(_pages(pdf)[0].mediabox.width)) == 60  # 120 px at 144 dpi = 60 pt


def test_a_jpeg_is_embedded_untouched():
    pdf = ep.epub_images_to_pdf(make_epub(toc=None), backend="reportlab")
    filters = [str(p["/Resources"]["/XObject"][k].get("/Filter")) for p in _pages(pdf) for k in p["/Resources"]["/XObject"]]
    assert sum("DCTDecode" in f for f in filters) == 2


def test_path_and_bytes_sources_agree(tmp_path):
    data = make_epub()
    path = tmp_path / "book.epub"
    path.write_bytes(data)
    assert len(_pages(ep.epub_images_to_pdf(path))) == len(_pages(ep.epub_images_to_pdf(data))) == 4


def test_is_image_epub():
    assert ep.is_image_epub(make_epub())
    assert ep.is_image_epub(make_epub(text_pages=0))
    assert not ep.is_image_epub(make_epub(text_pages=40))  # mostly prose
    assert not ep.is_image_epub(b"not a zip")


def test_a_text_epub_is_refused_by_the_image_route():
    book = make_epub(text_pages=1)
    # strip the images' pages: an epub whose spine holds prose only
    buf = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(book)) as src, zipfile.ZipFile(buf, "w") as dst:
        for info in src.infolist():
            data = src.read(info)
            if info.filename.endswith("content.opf"):
                import re

                data = re.sub(rb'<itemref idref="p\d"/>', b"", data)
            dst.writestr(info.filename, data)
    with pytest.raises(ValueError, match="no page images"):
        ep.epub_images_to_pdf(buf.getvalue())


def test_a_bad_backend_is_refused():
    with pytest.raises(ValueError, match="backend"):
        ep.epub_images_to_pdf(make_epub(), backend="calibre")


def test_epub_to_pdf_routes_by_what_the_book_is(monkeypatch):
    calls = []
    import pdfdol.tools as tools

    monkeypatch.setattr(tools, "ebook_convert_to_pdf", lambda src, **kw: calls.append(kw) or b"%PDF-calibre")
    assert len(_pages(ep.epub_to_pdf(make_epub()))) == 4 and not calls
    assert ep.epub_to_pdf(make_epub(text_pages=40)) == b"%PDF-calibre"
    assert calls == [{"extension": ".epub"}]


def test_the_general_entry_points_take_the_image_route(tmp_path):
    from pdfdol import any_to_pdf_bytes
    from pdfdol.tools import get_format_converter, key_and_value_to_pdf_bytes

    path = tmp_path / "score.epub"
    path.write_bytes(make_epub())
    assert len(_pages(any_to_pdf_bytes(str(path)))) == 4
    assert len(_pages(key_and_value_to_pdf_bytes("score.epub", path.read_bytes()))) == 4
    assert get_format_converter(".epub") is ep.epub_to_pdf
