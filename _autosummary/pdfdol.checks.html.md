# pdfdol.checks

Checks that verify a PDF, rather than looking at a few of its pages.

`text_overlaps` finds text lines whose boxes overlap, the signature of a broken
pagination (a block drawn on top of another). `text_layer_report` says whether the
text layer is real: born digital, scan with an OCR layer, or image only. Both need PyMuPDF, which is part of the
`figures` (and `chromium`) extra of pdfdol.

### Functions

| [`text_layer_report`](#pdfdol.checks.text_layer_report)(pdf, \*[, n_samples, ...])    | Is the text layer real? Born-digital, scan with OCR, or image only.               |
|--------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------|
| [`text_overlaps`](#pdfdol.checks.text_overlaps)(pdf, \*[, min_frac, snippet_len]) | Pages (1-based) with text lines that overlap, and the pairs of overlapping lines. |

### pdfdol.checks.text_layer_report(pdf, `*`, n_samples=12, full_page_image_frac=0.8, invisible_frac=0.5, min_chars=20, math_font_hints=('symbol', 'stix', 'mt-extra', 'mtextra', 'cmsy', 'cmmi', 'cmex', 'math'))

Is the text layer real? Born-digital, scan with OCR, or image only.

`get_text()` returns text in the first two cases and they look alike, but an OCR
layer usually drops display equations. Pages are sampled evenly; each reports its
characters, the share of the page its images cover (their union), and its invisible
characters (render mode 3 or zero opacity, how OCR text is laid over a scan).

* **Parameters:**
  * **pdf** – path, bytes, file object or an open PyMuPDF document.
  * **n_samples** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – how many pages to sample (all of them if the PDF is shorter).
  * **full_page_image_frac** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – image coverage that counts as a full-page scan.
  * **invisible_frac** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – share of invisible characters that marks an OCR layer.
  * **min_chars** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – fewer characters than this on a page means it has no text.
  * **math_font_hints** ([`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)]) – lowercase font-name fragments that count as math fonts.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)
* **Returns:**
  `{"verdict": "digital"|"ocr"|"image"|"mixed"|"empty", "n_pages", "pages": [...],
  "fonts": [...], "math_fonts": [...]}`; each page row has `page` (1-based),
  `chars`, `image_coverage`, `invisible_chars` and its own `verdict`.
  The document verdict is the verdict of a strict majority of the sampled pages
  that are not empty, else `"mixed"`. `fonts` lists the visible fonts of the
  sampled pages. Math fonts (Symbol, STIX, MT-Extra…) point to real formula glyphs.

Limits: text drawn visibly over or under a scan, or clip-only text (render mode 7), is not
seen as an OCR layer; a scan stored as tiles is measured by the union of its tiles.

### pdfdol.checks.text_overlaps(pdf, `*`, min_frac=0.3, snippet_len=40)

Pages (1-based) with text lines that overlap, and the pairs of overlapping lines.

Two lines overlap when the area they share is at least `min_frac` of the
smaller line’s area. An empty dict means no overlapping text.

* **Parameters:**
  * **pdf** – path, bytes, or an open PyMuPDF document.
  * **min_frac** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – overlap threshold, as a fraction of the smaller line box.
  * **snippet_len** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – how many characters of each line to report.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`int`](https://docs.python.org/3/builtins/functions.html#int), [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]]

```pycon
>>> import io
>>> from reportlab.pdfgen import canvas
>>> def make(y2):
...     buf = io.BytesIO(); c = canvas.Canvas(buf)
...     c.drawString(72, 700, "first line of text"); c.drawString(72, y2, "second line of text")
...     c.save(); return buf.getvalue()
>>> text_overlaps(make(100))
{}
>>> text_overlaps(make(699))
{1: [('first line of text', 'second line of text')]}
```
