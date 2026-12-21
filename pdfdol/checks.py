"""Checks that verify a PDF, rather than looking at a few of its pages.

``text_overlaps`` finds text lines whose boxes overlap, the signature of a broken
pagination (a block drawn on top of another). ``text_layer_report`` says whether the
text layer is real: born digital, scan with an OCR layer, or image only. Both need PyMuPDF, which is part of the
``figures`` (and ``chromium``) extra of pdfdol.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

DFLT_OVERLAP_MIN_FRAC = 0.3
DFLT_SNIPPET_LEN = 40


def _open_pdf(pdf):
    try:
        import fitz  # PyMuPDF
    except ImportError as e:
        raise ImportError(
            "This needs PyMuPDF: install pymupdf (the figures or chromium extra of pdfdol)"
        ) from e
    if isinstance(pdf, (bytes, bytearray)):
        return fitz.open(stream=bytes(pdf), filetype="pdf")
    if isinstance(pdf, (str, Path)):
        return fitz.open(str(pdf))
    if hasattr(pdf, "read"):  # a file object
        return fitz.open(stream=pdf.read(), filetype="pdf")
    if isinstance(pdf, fitz.Document):
        return pdf
    raise TypeError(
        f"expected a path, bytes, a file object or an open PyMuPDF document, not {type(pdf).__name__}"
    )


def text_overlaps(
    pdf,
    *,
    min_frac: float = DFLT_OVERLAP_MIN_FRAC,
    snippet_len: int = DFLT_SNIPPET_LEN,
) -> dict[int, list[tuple[str, str]]]:
    """Pages (1-based) with text lines that overlap, and the pairs of overlapping lines.

    Two lines overlap when the area they share is at least ``min_frac`` of the
    smaller line's area. An empty dict means no overlapping text.

    :param pdf: path, bytes, or an open PyMuPDF document.
    :param min_frac: overlap threshold, as a fraction of the smaller line box.
    :param snippet_len: how many characters of each line to report.

    >>> import io
    >>> from reportlab.pdfgen import canvas
    >>> def make(y2):
    ...     buf = io.BytesIO(); c = canvas.Canvas(buf)
    ...     c.drawString(72, 700, "first line of text"); c.drawString(72, y2, "second line of text")
    ...     c.save(); return buf.getvalue()
    >>> text_overlaps(make(100))  # doctest: +SKIP
    {}
    >>> text_overlaps(make(699))  # doctest: +SKIP
    {1: [('first line of text', 'second line of text')]}
    """
    import fitz

    doc = _open_pdf(pdf)
    out = {}
    for i, page in enumerate(doc):
        lines = []
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                text = "".join(s["text"] for s in line["spans"]).strip()
                if text:
                    lines.append((fitz.Rect(line["bbox"]), text))
        hits = []
        for a, (ra, ta) in enumerate(lines):
            for rb, tb in lines[a + 1 :]:
                shared = ra & rb
                if shared.is_empty:
                    continue
                smaller = min(ra.get_area(), rb.get_area()) or 1
                if shared.get_area() / smaller >= min_frac:
                    hits.append((ta[:snippet_len], tb[:snippet_len]))
        if hits:
            out[i + 1] = hits
    return out


DFLT_TEXT_LAYER_SAMPLES = 12
DFLT_FULL_PAGE_IMAGE_FRAC = 0.8  # an image covering this share of the page is a scan
DFLT_INVISIBLE_FRAC = 0.5  # this share of invisible characters marks an OCR layer
DFLT_MIN_CHARS = 20  # fewer characters than this counts as "no text"
_MATH_FONT_HINTS = ("symbol", "stix", "mt-extra", "mtextra", "cmsy", "cmmi", "cmex", "math")


def _sample_indices(n_pages: int, n_samples: int) -> list[int]:
    if n_samples < 1:
        raise ValueError(f"n_samples must be at least 1, got {n_samples}")
    if n_samples >= n_pages:
        return list(range(n_pages))
    step = n_pages / n_samples
    return sorted({int(i * step + step / 2) for i in range(n_samples)})


def text_layer_report(
    pdf,
    *,
    n_samples: int = DFLT_TEXT_LAYER_SAMPLES,
    full_page_image_frac: float = DFLT_FULL_PAGE_IMAGE_FRAC,
    invisible_frac: float = DFLT_INVISIBLE_FRAC,
    min_chars: int = DFLT_MIN_CHARS,
    math_font_hints: tuple[str, ...] = _MATH_FONT_HINTS,
) -> dict:
    """Is the text layer real? Born-digital, scan with OCR, or image only.

    ``get_text()`` returns text in the first two cases and they look alike, but an OCR
    layer usually drops display equations. Pages are sampled evenly; each reports its
    characters, the share of the page its images cover (their union), and its invisible
    characters (render mode 3 or zero opacity, how OCR text is laid over a scan).

    :param pdf: path, bytes, file object or an open PyMuPDF document.
    :param n_samples: how many pages to sample (all of them if the PDF is shorter).
    :param full_page_image_frac: image coverage that counts as a full-page scan.
    :param invisible_frac: share of invisible characters that marks an OCR layer.
    :param min_chars: fewer characters than this on a page means it has no text.
    :param math_font_hints: lowercase font-name fragments that count as math fonts.
    :return: ``{"verdict": "digital"|"ocr"|"image"|"mixed"|"empty", "n_pages", "pages": [...],
        "fonts": [...], "math_fonts": [...]}``; each page row has ``page`` (1-based),
        ``chars``, ``image_coverage``, ``invisible_chars`` and its own ``verdict``.
        The document verdict is the verdict of a strict majority of the sampled pages
        that are not empty, else ``"mixed"``. ``fonts`` lists the visible fonts of the
        sampled pages. Math fonts (Symbol, STIX, MT-Extra...) point to real formula glyphs.

    Limits: text drawn visibly over or under a scan, or clip-only text (render mode 7), is not
    seen as an OCR layer; a scan stored as tiles is measured by the union of its tiles.
    """
    doc = _open_pdf(pdf)
    if doc.is_encrypted and doc.needs_pass:
        raise ValueError("The PDF is encrypted: decrypt it before asking for its text layer")
    rows, fonts = [], set()
    for i in _sample_indices(len(doc), n_samples):
        page = doc[i]
        coverage = _image_coverage(page)
        chars = invisible = 0
        for span in page.get_texttrace():
            n = len(span["chars"])
            chars += n
            if span["type"] == 3 or span["opacity"] == 0:
                invisible += n
            else:
                fonts.add(span["font"])
        scanned = coverage >= full_page_image_frac
        if chars < min_chars:
            verdict = "image" if scanned else "empty"
        elif scanned and invisible / chars >= invisible_frac:
            verdict = "ocr"
        else:
            verdict = "digital"
        rows.append(
            {
                "page": i + 1,
                "chars": chars,
                "image_coverage": round(min(coverage, 1.0), 3),
                "invisible_chars": invisible,
                "verdict": verdict,
            }
        )
    votes = Counter(r["verdict"] for r in rows if r["verdict"] != "empty")
    verdict = "empty"
    if votes:
        top, n_top = votes.most_common(1)[0]
        verdict = top if n_top * 2 > sum(votes.values()) else "mixed"
    fonts = sorted(fonts)
    return {
        "verdict": verdict,
        "n_pages": len(doc),
        "pages": rows,
        "fonts": fonts,
        "math_fonts": [f for f in fonts if any(h in f.lower() for h in math_font_hints)],
    }


_COVERAGE_GRID = 40  # the union of image boxes is measured on this grid per side


def _image_coverage(page) -> float:
    """Share of the page covered by the union of its images (a tiled scan counts whole)."""
    # image boxes are in unrotated page coordinates, so measure against the unrotated page
    rect, n = page.rect * page.derotation_matrix, _COVERAGE_GRID
    if rect.get_area() <= 0:
        return 0.0
    covered = [[False] * n for _ in range(n)]
    for info in page.get_image_info():
        x0, y0, x1, y1 = info["bbox"]
        cols = range(
            max(0, int((x0 - rect.x0) / rect.width * n + 0.5)),
            min(n, int((x1 - rect.x0) / rect.width * n + 0.5)),
        )
        rows = range(
            max(0, int((y0 - rect.y0) / rect.height * n + 0.5)),
            min(n, int((y1 - rect.y0) / rect.height * n + 0.5)),
        )
        for r in rows:
            for c in cols:
                covered[r][c] = True
    return sum(map(sum, covered)) / (n * n)
