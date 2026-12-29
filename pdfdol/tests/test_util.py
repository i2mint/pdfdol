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
    NullObject,
    NumberObject,
)
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from pdfdol import util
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


def _icc(n, colour_range=None):
    profile = DecodedStreamObject()
    profile.set_data(b"")
    profile[NameObject("/N")] = NumberObject(n)
    if colour_range:
        profile[NameObject("/Range")] = ArrayObject(map(NumberObject, colour_range))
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


def _page_with_annotations(annotations):
    page = _page(b"")
    page[NameObject("/Annots")] = annotations
    return page


def _page_of_forms(forms, content=b"/A Do", *, own=None):
    """A page with these forms, ``{name: content}``.

    ``own`` gives some of them resources of their own: ``{form: {name: form it means}}``.
    """
    xobjects = DictionaryObject()
    for name, form_content in forms.items():
        form = DecodedStreamObject()
        form.set_data(form_content)
        form[NameObject("/Type")] = NameObject("/XObject")
        form[NameObject("/Subtype")] = NameObject("/Form")
        form[NameObject("/BBox")] = ArrayObject(map(NumberObject, (0, 0, *PAGE)))
        xobjects[NameObject(name)] = form
    for name, meanings in (own or {}).items():
        named = {NameObject(n): xobjects[meant] for n, meant in meanings.items()}
        xobjects[name][NameObject("/Resources")] = DictionaryObject(
            {NameObject("/XObject"): DictionaryObject(named)}
        )
    resources = DictionaryObject({NameObject("/XObject"): xobjects})
    return _page(content, resources=resources)


LINK = {NameObject("/Subtype"): NameObject("/Link")}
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
    "name of a missing object": lambda: _page(b"/Im9 Do"),
    "white fill, black stroke": lambda: _page(b"1 g 0 0 90 90 re B"),
    "black fill, white stroke": lambda: _page(b"1 G 0 0 90 90 re b*"),
    "black stroke beside a white fill": lambda: _page(b"1 g 0 0 90 90 re S"),
    "black again in a new colour space": lambda: _page(
        b"1 g /DeviceRGB cs " + FULL_PAGE
    ),
    "shading": lambda: _page(b"/Sh1 sh"),
    "lab colour in an icc profile": lambda: _page(
        b"/Cs1 cs 1 1 1 sc " + FULL_PAGE,
        resources=_icc(3, (0, 100, -128, 127, -128, 127)),
    ),
    "black form": lambda: _page_of_forms({"/A": FULL_PAGE}),
    "form in black after the same in white": lambda: _page_of_forms(
        {"/A": FULL_PAGE}, b"q 1 g /A Do Q /A Do"
    ),
    "stroked form in black after the same in white": lambda: _page_of_forms(
        {"/A": b"0 0 90 90 re S"}, b"1 g 1 G /A Do 0 G /A Do"
    ),
    "form whose names mean something else in another form": lambda: _page_of_forms(
        {
            "/P": b"/A Do",
            "/Q": b"/A Do",
            "/A": b"/X Do",
            "/Ink": FULL_PAGE,
            "/None": b"",
        },
        b"/P Do /Q Do",
        own={"/P": {"/A": "/A", "/X": "/None"}, "/Q": {"/A": "/A", "/X": "/Ink"}},
    ),
    "restore without a save": lambda: _page(b"1 g Q " + FULL_PAGE),
    "form in a form, named by the page": lambda: _page_of_forms(
        {"/A": b"/B Do", "/B": FULL_PAGE}
    ),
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
    "null annotation": lambda: _page_with_annotations(NullObject()),
    "null and link annotations": lambda: _page_with_annotations(
        ArrayObject([NullObject(), DictionaryObject(LINK)])
    ),
    "white fill and stroke": lambda: _page(b"1 g 1 G 0 0 90 90 re B"),
    "white stroke": lambda: _page(b"1 G 0 0 90 90 re S"),
    "white form": lambda: _page_of_forms({"/A": b"1 g " + FULL_PAGE}),
    "white passed on to a form": lambda: _page_of_forms(
        {"/A": FULL_PAGE}, b"1 g /A Do"
    ),
    "form with a name of its own": lambda: _page_of_forms(
        {"/A": b"/Y Do", "/Y": FULL_PAGE, "/None": b""}, own={"/A": {"/Y": "/None"}}
    ),
    "white after a form in black": lambda: _page_of_forms(
        {"/A": b"0 g"}, b"1 g /A Do " + FULL_PAGE
    ),
    "white background, icc with the usual range": lambda: _page(
        b"/Cs1 cs 1 1 1 sc " + FULL_PAGE, resources=_icc(3, (0, 1, 0, 1, 0, 1))
    ),
    "popup": lambda: _page(b"", annotation="/Popup"),
    "form that paints itself": lambda: _page_of_forms({"/A": b"/A Do"}),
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


def test_min_n_characters_is_about_the_text_only():
    short = PAGES_WITH_CONTENT["text"]()
    assert is_page_empty(short, 50)
    assert not is_page_empty(short, 5)


def test_each_form_is_read_once(monkeypatch):
    reads = []

    class CountedStream(util.ContentStream):
        def __init__(self, *args, **kwargs):
            reads.append(1)
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(util, "ContentStream", CountedStream)
    names = [f"/F{i}" for i in range(12)]  # each paints the next one twice
    forms = {a: f"{b} Do {b} Do".encode() for a, b in zip(names, names[1:])}
    page = _page_of_forms({**forms, names[-1]: b""}, b"/F0 Do /F1 Do /F5 Do")
    assert not util.has_graphics(page)
    assert len(reads) == len(names)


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
