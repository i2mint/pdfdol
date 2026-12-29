"""Tests for pdfdol.util: which pages count as empty. Every page is made here."""

import io
from functools import partial

import pypdf
import pytest
from PIL import Image
from pypdf.generic import (
    ArrayObject,
    DecodedStreamObject,
    DictionaryObject,
    FloatObject,
    NameObject,
    NumberObject,
)
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from pdfdol.util import is_page_empty, remove_empty_pages

PAGE = (200, 200)


def _image(colour="teal"):
    buf = io.BytesIO()
    Image.new("RGB", (20, 20), colour).save(buf, "PNG")
    buf.seek(0)
    return ImageReader(buf)


def _drawn_page(draw):
    """The page that ``draw(canvas)`` makes."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=PAGE)
    draw(c)
    c.showPage()
    c.save()
    return pypdf.PdfReader(buf).pages[0]


def _page(content: bytes, *, resources=None, annotation=None):
    """A page with this content stream, as other programs write it."""
    writer = pypdf.PdfWriter()
    page = writer.add_blank_page(*PAGE)
    stream = DecodedStreamObject()
    stream.set_data(content)
    page[NameObject("/Contents")] = writer._add_object(stream)
    page[NameObject("/Resources")] = resources or DictionaryObject()
    if annotation:
        note = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Annot"),
                NameObject("/Subtype"): NameObject(annotation),
                NameObject("/Rect"): ArrayObject(map(NumberObject, (10, 10, 90, 90))),
            }
        )
        page[NameObject("/Annots")] = ArrayObject([writer._add_object(note)])
    buf = io.BytesIO()
    writer.write(buf)
    return pypdf.PdfReader(buf).pages[0]


def _colour_space(*definition):
    return DictionaryObject(
        {
            NameObject("/ColorSpace"): DictionaryObject(
                {NameObject("/Cs1"): ArrayObject(definition)}
            )
        }
    )


def _icc(n):
    profile = DecodedStreamObject()
    profile.set_data(b"")
    profile[NameObject("/N")] = NumberObject(n)
    return _colour_space(NameObject("/ICCBased"), profile)


def _separation():
    return _colour_space(
        NameObject("/Separation"),
        NameObject("/Spot"),
        NameObject("/DeviceGray"),
        DictionaryObject(
            {
                NameObject("/FunctionType"): NumberObject(2),
                NameObject("/Domain"): ArrayObject([FloatObject(0), FloatObject(1)]),
                NameObject("/N"): NumberObject(1),
            }
        ),
    )


def _form_with_image(c):
    c.beginForm("figure")
    c.drawImage(_image(), 0, 0, 100, 100)
    c.endForm()
    c.doForm("figure")


def _empty_form(c):
    c.beginForm("nothing")
    c.endForm()
    c.doForm("nothing")


FULL_PAGE = b"0 0 200 200 re f"
INLINE_IMAGE = b"q 90 0 0 90 0 0 cm BI /W 1 /H 1 /CS /G /BPC 8 ID \x00 EI Q"

PAGES_WITH_CONTENT = {
    "text": lambda: _drawn_page(lambda c: c.drawString(20, 20, "a tide table")),
    "image": lambda: _drawn_page(lambda c: c.drawImage(_image(), 0, 0, *PAGE)),
    "scan of a blank sheet": lambda: _drawn_page(
        lambda c: c.drawImage(_image("white"), 0, 0, *PAGE)
    ),
    "image in a form": lambda: _drawn_page(_form_with_image),
    "inline image": lambda: _page(INLINE_IMAGE),
    "line": lambda: _drawn_page(lambda c: c.line(10, 10, 90, 90)),
    "filled shape": lambda: _page(b"0.2 0.4 0.6 rg " + FULL_PAGE),
    "black by default": lambda: _page(FULL_PAGE),
    "black after a restored white": lambda: _page(b"q 1 g Q " + FULL_PAGE),
    "spot colour at full ink": lambda: _page(
        b"/Cs1 cs 1 scn " + FULL_PAGE, resources=_separation()
    ),
    "colour of an unknown space": lambda: _page(b"/Cs9 cs 1 1 1 sc " + FULL_PAGE),
    "ink annotation": lambda: _page(b"", annotation="/Ink"),
    "damaged content": lambda: _page(b"Do"),
}

EMPTY_PAGES = {
    "nothing": lambda: _page(b""),
    "spaces": lambda: _drawn_page(lambda c: c.drawString(20, 20, "   ")),
    "white background, gray": lambda: _page(b"1 g " + FULL_PAGE),
    "white background, rgb": lambda: _page(b"1 1 1 rg " + FULL_PAGE),
    "white background, cmyk": lambda: _page(b"0 0 0 0 k " + FULL_PAGE),
    "white background, icc": lambda: _page(
        b"/Cs1 cs 1 1 1 sc " + FULL_PAGE, resources=_icc(3)
    ),
    "path used only to clip": lambda: _page(b"0 0 200 200 re W n"),
    "empty form": lambda: _drawn_page(_empty_form),
    "name of a missing object": lambda: _page(b"/Im9 Do"),
    "link": lambda: _page(b"", annotation="/Link"),
}


@pytest.mark.parametrize("name", PAGES_WITH_CONTENT)
def test_page_with_content_is_not_empty(name):
    assert not is_page_empty(PAGES_WITH_CONTENT[name]())


@pytest.mark.parametrize("name", EMPTY_PAGES)
def test_page_with_nothing_to_see_is_empty(name):
    assert is_page_empty(EMPTY_PAGES[name]())


def test_text_only_looks_at_the_text_alone():
    assert is_page_empty(PAGES_WITH_CONTENT["image"](), text_only=True)
    assert not is_page_empty(PAGES_WITH_CONTENT["text"](), text_only=True)


def _five_page_pdf(path):
    c = canvas.Canvas(str(path), pagesize=PAGE)
    c.drawString(20, 20, "first")
    c.showPage()
    c.showPage()  # blank
    c.drawImage(_image(), 0, 0, *PAGE)
    c.showPage()
    c.circle(100, 100, 50)
    c.showPage()
    c.drawString(20, 20, "last")
    c.showPage()
    c.save()
    return str(path)


def test_remove_empty_pages_keeps_pages_of_pictures(tmp_path):
    source = _five_page_pdf(tmp_path / "in.pdf")
    out = remove_empty_pages(source)
    pages = pypdf.PdfReader(out).pages
    assert len(pages) == 4  # all but the blank one, in their order
    assert [p.extract_text().strip() for p in pages] == ["first", "", "", "last"]
    assert len(pages[1].images) == 1


def test_remove_empty_pages_by_text_alone(tmp_path):
    source = _five_page_pdf(tmp_path / "in.pdf")
    by_text = partial(is_page_empty, text_only=True)
    out = remove_empty_pages(source, str(tmp_path / "o.pdf"), page_is_empty=by_text)
    assert len(pypdf.PdfReader(out).pages) == 2
