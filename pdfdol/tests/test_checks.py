"""Tests for text_layer_report on synthetic PDFs (digital, OCR layer, image only)."""

import io

import pytest

fitz = pytest.importorskip("fitz")

from pdfdol import text_layer_report

TEXT = "The quick brown fox jumps over the lazy dog. " * 3


def _scan_png():
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 60, 80), False)
    pix.clear_with(200)
    return pix.tobytes("png")


def _make(*, image=False, text=False, invisible=False, n_pages=1):
    doc = fitz.open()
    for _ in range(n_pages):
        page = doc.new_page()
        if image:
            page.insert_image(page.rect, stream=_scan_png(), keep_proportion=False)
        if text:
            page.insert_text(
                (72, 100), TEXT, fontsize=11, render_mode=3 if invisible else 0
            )
    return doc.tobytes()


def test_born_digital():
    r = text_layer_report(_make(text=True))
    assert r["verdict"] == "digital"
    assert r["pages"][0]["invisible_chars"] == 0


def test_ocr_layer_over_scan():
    r = text_layer_report(_make(image=True, text=True, invisible=True))
    assert r["verdict"] == "ocr"
    assert r["pages"][0]["image_coverage"] > 0.9
    assert r["pages"][0]["invisible_chars"] > 0


def test_image_only():
    assert text_layer_report(_make(image=True))["verdict"] == "image"


def test_samples_pages_evenly():
    r = text_layer_report(_make(text=True, n_pages=30), n_samples=5)
    assert len(r["pages"]) == 5
    assert r["n_pages"] == 30


def test_tiled_scan_is_an_image():
    doc = fitz.open()
    page = doc.new_page()
    h = page.rect.height / 10
    for k in range(10):
        page.insert_image(
            fitz.Rect(0, k * h, page.rect.width, (k + 1) * h),
            stream=_scan_png(),
            keep_proportion=False,
        )
    assert text_layer_report(doc.tobytes())["verdict"] == "image"


def test_tie_is_mixed_and_stable():
    doc = fitz.open()
    doc.insert_pdf(fitz.open("pdf", _make(text=True)))
    doc.insert_pdf(fitz.open("pdf", _make(image=True)))
    assert text_layer_report(doc.tobytes())["verdict"] == "mixed"


def test_empty_page_and_bad_n_samples():
    blank = fitz.open()
    blank.new_page()
    assert text_layer_report(blank.tobytes())["verdict"] == "empty"
    with pytest.raises(ValueError):
        text_layer_report(_make(text=True), n_samples=0)


def test_fonts_reported():
    r = text_layer_report(_make(text=True))
    assert r["fonts"] and r["math_fonts"] == []


def test_encrypted_is_a_clear_error():
    doc = fitz.open()
    doc.new_page()
    data = doc.tobytes(encryption=fitz.PDF_ENCRYPT_AES_256, user_pw="x", owner_pw="y")
    with pytest.raises(ValueError, match="encrypted"):
        text_layer_report(data)


@pytest.mark.parametrize("rotation", [90, 270])
def test_rotated_scan_is_still_an_ocr_page(rotation):
    doc = fitz.open(stream=_make(image=True, text=True, invisible=True), filetype="pdf")
    doc[0].set_rotation(rotation)
    assert text_layer_report(doc.tobytes())["verdict"] == "ocr"


def test_unlocked_document_is_accepted():
    doc = fitz.open()
    doc.new_page().insert_text((72, 100), TEXT)
    locked = fitz.open(
        stream=doc.tobytes(encryption=fitz.PDF_ENCRYPT_AES_256, user_pw="x", owner_pw="y"),
        filetype="pdf",
    )
    assert locked.authenticate("x")
    assert text_layer_report(locked)["verdict"] == "digital"


def test_math_font_hints_are_a_parameter():
    r = text_layer_report(_make(text=True), math_font_hints=("helv",))
    assert r["math_fonts"] == r["fonts"] != []


def test_blank_pages_do_not_vote():
    doc = fitz.open(stream=_make(text=True), filetype="pdf")
    for _ in range(5):
        doc.new_page()
    assert text_layer_report(doc.tobytes())["verdict"] == "digital"
