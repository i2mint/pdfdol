"""Tests of what the converters hand to wkhtmltopdf, and of how they read their source.

wkhtmltopdf itself is replaced: the command line and the input it would get are recorded.
"""

import io
import subprocess
import sys

import pdfkit
import pytest
from PIL import Image

from pdfdol.tools import (
    _resolve_src_kind,
    get_format_converter,
    get_pdf,
    key_and_value_to_pdf_bytes,
    markdown_to_pdf,
)

ACCENTS = "Été à Zürich – où ?"
DEFAULTS = {
    "--encoding": "UTF-8",
    "--page-size": "A4",
    "--margin-top": "10mm",
    "--margin-right": "10mm",
    "--margin-bottom": "10mm",
    "--margin-left": "10mm",
}


@pytest.fixture
def printed(monkeypatch):
    """The runs of wkhtmltopdf: a list of (command line, input)."""
    runs = []

    class Popen:
        returncode = 0

        def __init__(self, args, **_):
            self.args = args

        def communicate(self, input=None):
            runs.append((self.args, input))
            return b"%PDF-1.4 printed", b""

    configuration = type(
        "Configuration",
        (),
        {"wkhtmltopdf": "wkhtmltopdf", "environ": {}, "meta_tag_prefix": "pdfkit-"},
    )
    monkeypatch.setattr(pdfkit.pdfkit, "Configuration", configuration)
    monkeypatch.setattr(subprocess, "Popen", Popen)
    return runs


def _options(run):
    """The options of a command line, each with the value that wkhtmltopdf uses (the last)."""
    args = run[0]
    return {a: b for a, b in zip(args, args[1:]) if a.startswith("--")}


def _html_file(folder):
    path = folder / "page.html"
    path.write_text(f"<html><body>{ACCENTS}</body></html>", encoding="utf-8")
    return str(path)


SOURCES = {
    "html": f"<html><body>{ACCENTS}</body></html>",
    "markdown": f"# {ACCENTS}",
    "text": ACCENTS,
    "url": "https://example.com",
}


@pytest.mark.parametrize("kind", SOURCES)
def test_get_pdf_uses_its_defaults(printed, kind):
    get_pdf(SOURCES[kind], src_kind=kind)
    assert DEFAULTS.items() <= _options(printed[0]).items()


def test_get_pdf_of_a_file_uses_its_defaults(printed, tmp_path):
    get_pdf(_html_file(tmp_path))
    assert DEFAULTS.items() <= _options(printed[0]).items()


@pytest.mark.parametrize("name", ["page-size", "--page-size", "Page-Size"])
@pytest.mark.parametrize("kind", SOURCES)
def test_an_option_replaces_its_default_and_no_other(printed, kind, name):
    given = {name: "Letter"}
    get_pdf(SOURCES[kind], src_kind=kind, options=given)
    expected = {**DEFAULTS, "--page-size": "Letter"}
    assert expected.items() <= _options(printed[0]).items()
    assert printed[0][0].count("--page-size") == 1
    assert given == {name: "Letter"}


@pytest.mark.parametrize("name", ["page-size", "Page-Size", "--page-size"])
@pytest.mark.parametrize("kind", ["text", "markdown"])
def test_an_option_in_the_page_replaces_the_default(printed, kind, name):
    page = f'<meta name="pdfkit-{name}" content="Legal"><p>x</p>'
    get_pdf(page, src_kind=kind)
    assert _options(printed[0])["--page-size"] == "Legal"


@pytest.mark.parametrize("kind", ["text", "markdown"])
def test_options_in_the_page_have_the_prefix_of_the_configuration(printed, kind):
    configuration = pdfkit.pdfkit.Configuration()
    configuration.meta_tag_prefix = "acme-"
    ours = '<meta name="acme-page-size" content="Legal"><p>x</p>'
    other = '<meta name="pdfkit-page-size" content="Legal"><p>x</p>'
    for page in (ours, other):
        get_pdf(page, src_kind=kind, configuration=configuration)
    assert [_options(run)["--page-size"] for run in printed] == ["Legal", "A4"]


def test_the_default_stays_where_pdfkit_does_not_read_the_page(printed):
    page = '<html><meta name="pdfkit-page-size" content="Legal"><p>x</p></html>'
    get_pdf(page, src_kind="html")
    assert _options(printed[0])["--page-size"] == "A4"


def test_none_leaves_a_default_out_and_other_flags_in(printed):
    options = {"margin-top": None, "no-outline": None}
    get_pdf(SOURCES["html"], src_kind="html", options=options)
    args = printed[0][0]
    assert "--margin-top" not in args
    assert "--no-outline" in args and "--margin-left" in args


@pytest.mark.parametrize("part, side", [("header", "top"), ("footer", "bottom")])
def test_the_margin_of_a_header_or_footer_is_left_to_wkhtmltopdf(printed, part, side):
    get_pdf(SOURCES["html"], src_kind="html", options={f"{part}-html": "part.html"})
    get_pdf(
        SOURCES["html"],
        src_kind="html",
        options={f"{part}-html": "part.html", f"margin-{side}": "30mm"},
    )
    assert f"--margin-{side}" not in printed[0][0]
    assert "--margin-left" in printed[0][0]
    assert _options(printed[1])[f"--margin-{side}"] == "30mm"


@pytest.mark.parametrize("egress", [None, len])
def test_markdown_to_pdf_keeps_defaults_beside_options(printed, egress):
    markdown_to_pdf(SOURCES["markdown"], egress, options={"page-size": "Letter"})
    expected = {**DEFAULTS, "--page-size": "Letter"}
    assert expected.items() <= _options(printed[0]).items()


@pytest.mark.parametrize("extension", [".html", ".htm"])
def test_html_converter_prints_the_file_it_is_given(printed, tmp_path, extension):
    path = _html_file(tmp_path)
    assert get_format_converter(extension)(path).startswith(b"%PDF")
    args, _ = printed[0]
    assert path in args


def test_html_converter_takes_content_too(printed):
    page = "<h1>Tides</h1>"
    convert = get_format_converter(".html")
    convert(page)
    convert(page.encode())
    convert(bytearray(page.encode()))
    key_and_value_to_pdf_bytes("tides.html", page.encode())
    assert [given for _, given in printed] == [page.encode()] * 4


def test_html_that_ends_in_a_file_name_is_content(printed):
    page = "<p>see tides.html"
    get_format_converter(".html")(page)
    assert printed[0][1] == page.encode()


def test_html_converter_says_when_the_file_is_missing(printed, tmp_path):
    path = tmp_path / "absent.html"
    for absent in (path, str(path), tmp_path / "absent"):
        with pytest.raises(FileNotFoundError, match="absent"):
            get_format_converter(".html")(absent)
    assert not printed


POSTSCRIPT = b"""%!PS-Adobe-3.0 EPSF-3.0
%%BoundingBox: 0 0 10 10
%%EndComments
showpage
"""


def _image_bytes(format):
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), "teal").save(buf, format)
    return buf.getvalue()


@pytest.mark.parametrize(
    "format", ["PNG", "JPEG", "GIF", "BMP", "TIFF", "WEBP", "PPM", "SGI", "JPEG2000"]
)
def test_image_bytes_are_an_image_without_imghdr(monkeypatch, format):
    monkeypatch.setitem(sys.modules, "imghdr", None)  # as from Python 3.13 on
    data = _image_bytes(format)
    assert _resolve_src_kind(data) == "image"
    assert _resolve_src_kind(bytearray(data)) == "image"


@pytest.mark.parametrize(
    "data",
    [
        _image_bytes("PNG")[:20],
        b"BM\x0a\x0a\x00\x00\x00\x00\x00\x00",  # a size that holds line feeds
        b"RIFF\x0a\x0a\x00\x00WEBP",
        b"II+\x00\x08\x00\x00\x00",  # BigTIFF
    ],
)
def test_image_cut_short_is_still_an_image(data):
    assert _resolve_src_kind(data) == "image"


@pytest.mark.parametrize(
    "text",
    [
        b"",
        b"BMW and Audi",
        b"GIF is a format",
        b"RIFF raff",
        POSTSCRIPT,
        b"it starts with GIF89a",
        ACCENTS.encode(),
    ],
)
def test_text_bytes_are_text(text):
    assert _resolve_src_kind(text) == "text"


def test_examples_import_without_imghdr():
    code = "import sys; sys.modules['imghdr'] = None; import pdfdol.examples"
    subprocess.run([sys.executable, "-c", code], check=True, timeout=120)
