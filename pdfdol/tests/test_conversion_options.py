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


def test_an_option_in_the_page_replaces_the_default(printed):
    page = '<meta name="pdfkit-page-size" content="Legal"><p>x</p>'
    get_pdf(page, src_kind="text")
    assert _options(printed[0])["--page-size"] == "Legal"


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
    key_and_value_to_pdf_bytes("tides.html", page.encode())
    assert [given for _, given in printed] == [page.encode()] * 3


def test_html_converter_says_when_the_file_is_missing(printed, tmp_path):
    with pytest.raises(FileNotFoundError, match="absent.html"):
        get_format_converter(".html")(str(tmp_path / "absent.html"))
    assert not printed


def _image_bytes(format):
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), "teal").save(buf, format)
    return buf.getvalue()


@pytest.mark.parametrize("format", ["PNG", "JPEG", "GIF", "BMP", "TIFF", "WEBP", "PPM"])
def test_image_bytes_are_an_image_without_imghdr(monkeypatch, format):
    monkeypatch.setitem(sys.modules, "imghdr", None)  # as from Python 3.13 on
    data = _image_bytes(format)
    assert _resolve_src_kind(data) == "image"
    assert _resolve_src_kind(bytearray(data)) == "image"


def test_image_cut_short_is_still_an_image():
    assert _resolve_src_kind(_image_bytes("PNG")[:20]) == "image"


@pytest.mark.parametrize(
    "text", [b"", b"BMW and Audi", b"GIF is a format", b"RIFF raff", ACCENTS.encode()]
)
def test_text_bytes_are_text(text):
    assert _resolve_src_kind(text) == "text"


def test_examples_import_without_imghdr():
    code = "import sys; sys.modules['imghdr'] = None; import pdfdol.examples"
    subprocess.run([sys.executable, "-c", code], check=True, timeout=120)
