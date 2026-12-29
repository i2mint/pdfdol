> built 2026-12-29 20:37 UTC from 8c9f5c8 (master) · pdfdol 0.1.43. Details: build_info.json

# index.html.md

# pdfdol

Data Object Layer for PDF data: read the pdfs of a folder as a dict-like object of their text, pull out figures, tables and quoted passages, and convert ebooks and documents to pdf.

```bash
pip install pdfdol
```

[Documentation](https://i2mint.github.io/pdfdol/)

# Examples

## Pdf “Stores”

Get a dict-like object to list and read the pdfs of a folder, as text:

```none
>>> from pdfdol import PdfFilesReader
>>> from pdfdol.tests import get_test_pdf_folder
>>> folder_path = get_test_pdf_folder()
>>> pdfs = PdfFilesReader(folder_path)
>>> sorted(pdfs)
['sample_pdf_1', 'sample_pdf_2']
>>> assert pdfs['sample_pdf_2'] == [
...     'Page 1\nThis is a sample text for testing Python PDF tools.'
... ]
```

See that the values of a `PdfFilesReader` are lists of pages. If you need strings (i.e. all the pages together) you can add a decoder like so:

```python
from dol import add_decoder
page_separator = '---------------------'
pdfs = add_decoder(pdfs, decoder=page_separator.join)
```

If you need this at the level of the class, just do this:

```python
from dol import add_decoder
page_separator = '---------------------'
FilesReader = add_decoder(PdfFilesReader, decoder=page_separator.join)
# and then
pdfs = FilesReader(folder_path)
# ...
```

If you need to concatinate a bunch of pdfs together, you can do so in many ways. Here’s one:

```python
from dol import Files
from pdfdol import concat_pdfs

s = Files('~/Downloads/cosmograph_documentation_pdfs/')
concat_pdfs(s, key_order=sorted)
```

## Figures, tables and quoted passages (optional PyMuPDF)

To illustrate commentary about a paper: crop a figure or a table by its caption, and find where a quote sits on its page so it can be highlighted. Needs PyMuPDF: `pip install pymupdf` (the `figures` extra).

```python
from pdfdol import figure, figure_box, find_passage

png = figure('paper.pdf', 'Figure 3:')               # PNG bytes of the figure, caption included
png = figure('paper.pdf', 'Table 2')                 # a table (caption above or below it)
page, box, source = figure_box('paper.pdf', 'Figure 3:')  # where it is, and how it was found

p = find_passage('paper.pdf', 'the results hold across models')
p.page, p.boxes, p.source   # 0-based page, (x0, y0, x1, y1) boxes in points, 'text'
```

A figure is the graphics above its caption, else the short text blocks above it (a figure drawn as text), else the graphics beside it (side captions); it never grows across another caption or a body paragraph. A table is the table PyMuPDF detects next to its caption, else its rules (booktabs), else the nearer graphics. `source` says which, and `'caption-only'` or `'fallback'` says nothing better was found. Quotes match regardless of case, curly quotes, attached punctuation and words broken at a line end.

PyMuPDF is licensed AGPL-3.0, so whoever distributes or serves pdfdol together with it takes on the AGPL’s terms; pdfdol itself stays MIT and imports it only when these functions are called.

On a scanned page the text layer comes from OCR and its boxes can sit off the glyphs, so `find_passage` returns the page with no boxes (`source='none'`) unless you give it `ocr_words`, a function reading word boxes off the rendered page (`pdfdol.figures.ocracy_words` uses [ocracy](https://github.com/thorwhalen/ocracy)). A figure on a scanned page has no drawings to find it by, so it is read off the pixels: the ink above its caption, up to the prose or the caption above it (`source='pixels'`). That is still best effort; `figure_box(..., scan_strategy=...)` takes your own `(page, caption_box, *, max_up, max_gap) -> box` function, or `'layout'` to treat the scan like any page.

## Converting ebooks and documents to PDF (optional Calibre integration)

pdfdol natively converts images, HTML, and Markdown to PDF. For additional formats – EPUB, MOBI, DOCX, ODT, DJVU, RTF, and [many more](https://manual.calibre-ebook.com/conversion.html) – install [Calibre](https://calibre-ebook.com/download), which provides the `ebook-convert` command-line tool.

pdfdol does **not** depend on Calibre; it auto-detects the tool at runtime and uses it only for formats that have no built-in converter.

**Installing ebook-convert:**

| Platform                 | Command                                                                                              |
|--------------------------|------------------------------------------------------------------------------------------------------|
| macOS (Homebrew)         | `brew install --cask calibre`                                                                        |
| Debian / Ubuntu          | `sudo apt install calibre`                                                                           |
| Fedora / RHEL            | `sudo dnf install calibre`                                                                           |
| Linux servers (headless) | `sudo -v && wget -nv -O- https://download.calibre-ebook.com/linux-installer.sh | sudo sh /dev/stdin` |

The Linux CLI installer is self-contained (no GUI/X11 needed) and recommended for servers.  See https://calibre-ebook.com/download for all options.

```python
from pdfdol import ebook_convert_to_pdf, find_ebook_convert

# Check whether Calibre is available
if find_ebook_convert():
    pdf_bytes = ebook_convert_to_pdf("book.epub")
```

You can also go through the usual `get_pdf` entry point – it will automatically route to `ebook-convert` when it recognises the file extension:

```python
from pdfdol import get_pdf
pdf_bytes = get_pdf("book.epub")                     # returns PDF bytes
get_pdf("book.epub", egress="book.pdf")              # saves to file
```

### EPUBs made of page images (scores, comics, scans): no Calibre needed

Many epubs are just one full-resolution image per page. Calibre reflows those and PyMuPDF cuts the images across pages, so pdfdol reads the book’s structure instead: the spine gives the order, each image becomes one PDF page at its native size, and the table of contents becomes the PDF outline.

```python
from pdfdol import epub_images_to_pdf, is_image_epub

if is_image_epub("score.epub"):
    pdf_bytes = epub_images_to_pdf("score.epub")   # path or bytes in, PDF bytes out
```

`get_pdf("score.epub")` and the other epub routes do this on their own when the book is page images, and fall back to Calibre for a text book (`epub_to_pdf` is that choice). It needs nothing beyond pdfdol’s dependencies; `pip install "pdfdol[epub]"` adds img2pdf, which embeds every image format untouched (`backend="img2pdf"`, picked by default when installed). Options: `outline=False`, `dpi=` (default: each image’s own resolution, else one pixel per point).

### What cannot be converted

DRM-protected ebooks (Amazon KFX/AZW, Adobe-DRM EPUB) are encrypted, so neither Calibre nor pdfdol can read them; the DRM has to be removed first, where you are legally entitled to do so. Image-only sources (CBZ/CBR, DJVU, scanned PDF) do convert, but carry no text layer – extracting their words needs OCR, which pdfdol does not do.

### Custom converters

pdfdol maintains a **format converter registry** that maps file extensions to converter functions.  You can register your own:

```python
from pdfdol import register_format_converter, supported_extensions

def my_custom_converter(source):
    """source is a filepath (str) or raw bytes; must return PDF bytes."""
    ...

register_format_converter('.xyz', my_custom_converter)

# See everything that's currently supported
print(supported_extensions())
```

## Get pdf from various sources

Example with a URL

```py
pdf_data = get_pdf("https://pypi.org", src_kind="url")
print("Got PDF data of length:", len(pdf_data))
```

Example with HTML content

```py
html_content = "<html><body><h1>Hello, PDF!</h1></body></html>"
pdf_data = get_pdf(html_content, src_kind="html")
print("Got PDF data of length:", len(pdf_data))
```

Example saving to file

```py
filepath = get_pdf("https://pypi.org", egress="output.pdf", src_kind="url")
print("PDF saved to:", filepath)
```


# api.html.md

# API reference

| [`pdfdol`](_autosummary/pdfdol.html.md#module-pdfdol)   | Data Object Layers for PDF data.   |
|-------------------------------------------------------------------------|------------------------------------|


# _autosummary/pdfdol.html.md

# pdfdol

Data Object Layers for PDF data.

```pycon
>>> from pdfdol import PdfFilesReader
>>> from pdfdol.tests import get_test_pdf_folder
>>> folder_path = get_test_pdf_folder()
>>> s = PdfFilesReader(folder_path)
>>> sorted(s)
['sample_pdf_1', 'sample_pdf_2', 'sample_with_title']
>>> assert s['sample_pdf_2'] == [
...     'Page 1\nThis is a sample text for testing Python PDF tools.'
... ]
```

### Modules

| [`base`](_autosummary/pdfdol.base.html.md#module-pdfdol.base)         | Base objects for pdfdol                                                                 |
|----------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------|
| [`bundle`](_autosummary/pdfdol.bundle.html.md#module-pdfdol.bundle)     | Bundle several PDFs into one, with a contents page, per-document headers and bookmarks. |
| [`checks`](_autosummary/pdfdol.checks.html.md#module-pdfdol.checks)     | Checks that verify a PDF, rather than looking at a few of its pages.                    |
| [`chromium`](_autosummary/pdfdol.chromium.html.md#module-pdfdol.chromium) | Headless Chromium engine: print web pages designed for the screen.                      |
| [`download`](_autosummary/pdfdol.download.html.md#module-pdfdol.download) | Download PDF articles from markdown-formatted text.                                     |
| [`epub`](_autosummary/pdfdol.epub.html.md#module-pdfdol.epub)         | Epub to PDF without Calibre, for epubs that are pages of images.                        |
| [`figures`](_autosummary/pdfdol.figures.html.md#module-pdfdol.figures)   | Crop a figure or table out of a PDF by its caption, and locate a quoted passage.        |
| [`tools`](_autosummary/pdfdol.tools.html.md#module-pdfdol.tools)       | Pdf Tools.                                                                              |
| [`util`](_autosummary/pdfdol.util.html.md#module-pdfdol.util)         | Utils for pdfdol                                                                        |


# _autosummary/pdfdol.base.html.md

# pdfdol.base

Base objects for pdfdol

### Functions

| `html_to_pdf`(\*args, \*\*kwargs)      |    |
|----------------------------------------|----|
| `pdf_reader_to_text_pages`(pdf_reader) |    |


# _autosummary/pdfdol.bundle.html.md

# pdfdol.bundle

Bundle several PDFs into one, with a contents page, per-document headers and bookmarks.

`concat_pdfs` just joins documents. `bundle_pdf_bytes` keeps track of which
page each document starts on while joining, which is what makes these possible:

- `toc`: a contents page (several pages if needed) whose lines link to the
  documents’ first pages;
- `doc_header`: a band naming the document, added *above* its first page, so
  no content is covered;
- `outline`: one bookmark per document.

Rendering text uses `reportlab`, imported lazily: without `toc` and
`doc_header`, only `pypdf` is used.

```pycon
>>> import io, pypdf
>>> def blank(n, w=200, h=300):
...     writer = pypdf.PdfWriter()
...     for _ in range(n):
...         _ = writer.add_blank_page(width=w, height=h)
...     buf = io.BytesIO(); _ = writer.write(buf); return buf.getvalue()
>>> out = bundle_pdf_bytes({'a.pdf': blank(2), 'b.pdf': blank(1)}, outline=True)
>>> reader = pypdf.PdfReader(io.BytesIO(out))
>>> len(reader.pages), [o.title for o in reader.outline]
(3, ['a.pdf', 'b.pdf'])
```

### Module Attributes

| [`PAGE_SIZES`](_autosummary/pdfdol.bundle.html.md#pdfdol.bundle.PAGE_SIZES)   | Page sizes in points (1/72 inch), portrait.                                                                                                                                                                                              |
|---------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`TocRenderer`](_autosummary/pdfdol.bundle.html.md#pdfdol.bundle.TocRenderer)  | A contents renderer maps `(entries, title)` to the contents PDF bytes, or to `(pdf_bytes, link_rects)` where `link_rects[i]` is `(toc_page_index, (x0, y0, x1, y1))` for entry `i`, making that region a link to the entry's first page. |

### Functions

| [`add_header_band`](_autosummary/pdfdol.bundle.html.md#pdfdol.bundle.add_header_band)(page, text, \*[, height, ...])   | Extend `page` upward by `height` and draw `text` in the new band (in place).          |
|---------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------|
| [`bundle_pdf_bytes`](_autosummary/pdfdol.bundle.html.md#pdfdol.bundle.bundle_pdf_bytes)(items, \*[, toc, ...])          | Join PDFs, optionally adding a contents page, document headers and bookmarks.         |
| [`fit_pdf_to_page`](_autosummary/pdfdol.bundle.html.md#pdfdol.bundle.fit_pdf_to_page)(pdf_bytes[, page_size, ...])     | Put each page of `pdf_bytes` on a `page_size` page, scaled to fit and centered.       |
| [`render_contents_pdf`](_autosummary/pdfdol.bundle.html.md#pdfdol.bundle.render_contents_pdf)(entries[, title, ...])       | Default `TocRenderer`: a title, then one line per entry with its page range at right. |
| [`resolve_page_size`](_autosummary/pdfdol.bundle.html.md#pdfdol.bundle.resolve_page_size)(page_size)                     | Name (case-insensitive, see `PAGE_SIZES`) or `(w, h)` points -> `(w, h)`.             |

### Classes

| [`Entry`](_autosummary/pdfdol.bundle.html.md#pdfdol.bundle.Entry)(key, start_page, n_pages)   | One document in a bundle.   |
|------------------------------------------------------------------------------------|-----------------------------|

### *class* pdfdol.bundle.Entry(key, start_page, n_pages)

Bases: [`NamedTuple`](https://docs.python.org/3/library/typing.html#typing.NamedTuple)

One document in a bundle. `start_page` is 1-based, in the final PDF.

#### key *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Alias for field number 0

#### n_pages *: [int](https://docs.python.org/3/builtins/functions.html#int)*

Alias for field number 2

#### start_page *: [int](https://docs.python.org/3/builtins/functions.html#int)*

Alias for field number 1

### pdfdol.bundle.PAGE_SIZES *= {'A3': (841.89, 1190.55), 'A4': (595.28, 841.89), 'A5': (419.53, 595.28), 'legal': (612.0, 1008.0), 'letter': (612.0, 792.0)}*

Page sizes in points (1/72 inch), portrait.

### pdfdol.bundle.TocRenderer

A contents renderer maps `(entries, title)` to the contents PDF bytes, or to
`(pdf_bytes, link_rects)` where `link_rects[i]` is `(toc_page_index, (x0, y0, x1, y1))`
for entry `i`, making that region a link to the entry’s first page.

alias of [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`list`](https://docs.python.org/3/builtins/stdtypes.html#list), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes) | [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)]

### pdfdol.bundle.add_header_band(page, text, `*`, height=30, margin=36, font='Helvetica-Bold', font_size=9, gray=0.92)

Extend `page` upward by `height` and draw `text` in the new band (in place).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### pdfdol.bundle.bundle_pdf_bytes(items, `*`, toc=False, doc_header=None, outline=False, title=None, toc_title='Contents', header_height=30)

Join PDFs, optionally adding a contents page, document headers and bookmarks.

* **Parameters:**
  * **items** ([`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping) | [`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)) – `{key: pdf_bytes}` or an iterable of `(key, pdf_bytes)`, in order.
  * **toc** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool) | [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`list`](https://docs.python.org/3/builtins/stdtypes.html#list), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes), [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)]]) – `True` for the default contents page (`render_contents_pdf`), or a
    `TocRenderer` callable `(entries, title) -> bytes | (bytes, link_rects)`.
  * **doc_header** ([`None`](https://docs.python.org/3/builtins/constants.html#None) | [`bool`](https://docs.python.org/3/builtins/functions.html#bool) | [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Text of the band added above each document’s first page.
    `True` -> the key; a format string using `{key}`, `{start_page}`,
    `{n_pages}`; or a callable `key -> str`.
  * **outline** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Add one bookmark per document.
  * **title** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – PDF title metadata; also the contents page title if `toc_title` is
    left at its default.
  * **toc_title** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Title of the contents page.
  * **header_height** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – Height in points of the header band.
* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)

```pycon
>>> import io, pypdf
>>> w = pypdf.PdfWriter(); _ = w.add_blank_page(width=200, height=300)
>>> buf = io.BytesIO(); _ = w.write(buf); one = buf.getvalue()
>>> out = bundle_pdf_bytes({'a.pdf': one, 'b.pdf': one}, toc=True, doc_header='{key}')
>>> reader = pypdf.PdfReader(io.BytesIO(out))
>>> len(reader.pages)  # 1 contents page + 2 documents
3
>>> float(reader.pages[1].mediabox.height)  # 300 + header band
330.0
```

### pdfdol.bundle.fit_pdf_to_page(pdf_bytes, page_size='A4', `*`, margin=36, landscape_if_wider=True)

Put each page of `pdf_bytes` on a `page_size` page, scaled to fit and centered.

A page wider than tall gets a landscape page when `landscape_if_wider`.

```pycon
>>> import io, pypdf
>>> w = pypdf.PdfWriter(); _ = w.add_blank_page(width=1000, height=500)
>>> buf = io.BytesIO(); _ = w.write(buf)
>>> out = fit_pdf_to_page(buf.getvalue(), 'A4')
>>> [round(float(v)) for v in pypdf.PdfReader(io.BytesIO(out)).pages[0].mediabox[2:]]
[842, 595]
```

* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)

### pdfdol.bundle.render_contents_pdf(entries, title='Contents', `*`, page_size='A4', margin=36, line_height=18, font='Helvetica', title_font='Helvetica-Bold', font_size=10, title_size=16)

Default `TocRenderer`: a title, then one line per entry with its page range at right.

Returns `(pdf_bytes, link_rects)`.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)

### pdfdol.bundle.resolve_page_size(page_size)

Name (case-insensitive, see `PAGE_SIZES`) or `(w, h)` points -> `(w, h)`.

```pycon
>>> resolve_page_size('a4')
(595.28, 841.89)
>>> resolve_page_size((100, 200))
(100.0, 200.0)
```

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`float`](https://docs.python.org/3/builtins/functions.html#float), [`float`](https://docs.python.org/3/builtins/functions.html#float)]


# _autosummary/pdfdol.checks.html.md

# pdfdol.checks

Checks that verify a PDF, rather than looking at a few of its pages.

`text_overlaps` finds text lines whose boxes overlap, the signature of a broken
pagination (a block drawn on top of another). `text_layer_report` says whether the
text layer is real: born digital, scan with an OCR layer, or image only. Both need PyMuPDF, which is part of the
`figures` (and `chromium`) extra of pdfdol.

### Functions

| [`text_layer_report`](_autosummary/pdfdol.checks.html.md#pdfdol.checks.text_layer_report)(pdf, \*[, n_samples, ...])    | Is the text layer real? Born-digital, scan with OCR, or image only.               |
|--------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------|
| [`text_overlaps`](_autosummary/pdfdol.checks.html.md#pdfdol.checks.text_overlaps)(pdf, \*[, min_frac, snippet_len]) | Pages (1-based) with text lines that overlap, and the pairs of overlapping lines. |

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


# _autosummary/pdfdol.chromium.html.md

# pdfdol.chromium

Headless Chromium engine: print web pages designed for the screen.

wkhtmltopdf and WeasyPrint cannot print CSS grid, flex, `env()`, sticky headers or
scripts. `html_to_pdf_w_chromium` renders the page in Chromium with the viewport set
to the printable width, so the screen layout is the print layout, then fixes what
paginated output gets wrong:

- sticky/fixed elements become static (or are removed);
- single-track grids become flex columns with the same gap, *before* any keep-together
  rule. Without this, `break-inside: avoid` on grid items makes Chromium push an item
  to the next page without growing its grid row, and the next block is drawn on top of
  it;
- keep-together (`break-inside: avoid`) is applied to a configurable list of
  selectors, and headings keep with what follows.

The PDF is then checked with `pdfdol.checks.text_overlaps`, so a broken pagination is
never silent. Needs the `chromium` extra of pdfdol (playwright and PyMuPDF), then
`playwright install chromium`.

```pycon
>>> top, right, bottom, left = parse_margin("12mm 10mm")
>>> round(top), round(right), round(bottom), round(left)
(45, 38, 45, 38)
>>> round(printable_width_px("A4", "12mm 10mm"))
718
```

### Functions

| [`html_to_pdf_w_chromium`](_autosummary/pdfdol.chromium.html.md#pdfdol.chromium.html_to_pdf_w_chromium)(src[, egress, ...])   | Print a web page (URL, HTML file path or HTML string) to PDF with headless Chromium.      |
|-----------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------|
| [`parse_margin`](_autosummary/pdfdol.chromium.html.md#pdfdol.chromium.parse_margin)(margin)                         | CSS-style margin (1 to 4 values; px, mm, cm, in, pt) -> (top, right, bottom, left) in px. |
| [`printable_width_px`](_autosummary/pdfdol.chromium.html.md#pdfdol.chromium.printable_width_px)([page_format, margin])    | Width in CSS px of the area inside the margins.                                           |

### Exceptions

| [`PdfTextOverlapError`](_autosummary/pdfdol.chromium.html.md#pdfdol.chromium.PdfTextOverlapError)(overlaps)   | The PDF has overlapping text; `.overlaps` maps page -> overlapping line pairs.   |
|----------------------------------------------------------------------------------|----------------------------------------------------------------------------------|

### *exception* pdfdol.chromium.PdfTextOverlapError(overlaps)

Bases: [`ValueError`](https://docs.python.org/3/builtins/exceptions.html#ValueError)

The PDF has overlapping text; `.overlaps` maps page -> overlapping line pairs.

### pdfdol.chromium.html_to_pdf_w_chromium(src, egress=None, `*`, page_format='A4', margin='12mm 10mm', color_scheme='light', media='screen', remove=(), keep_together='.screen,.card,figure,table,tr,blockquote,li,h1,h2,h3,h4', keep_with_next='h1,h2,h3,h4', on_overlap='raise', overlap_min_frac=0.3, viewport_height=1000, wait_until='networkidle')

Print a web page (URL, HTML file path or HTML string) to PDF with headless Chromium.

* **Parameters:**
  * **src** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – URL, path to an HTML file, or an HTML string.
  * **egress** ([`None`](https://docs.python.org/3/builtins/constants.html#None) | [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)) – `None` -> bytes; a str -> save there and return the path; a callable
    -> applied to the bytes (as in `get_pdf`).
  * **page_format** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)) – `'A4'`, `'letter'`, … or `(w, h)` in points.
  * **margin** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – CSS-style margin, e.g. `"12mm 10mm"`.
  * **color_scheme** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – `'light'` or `'dark'` (`prefers-color-scheme`).
  * **media** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – CSS media to emulate; `'screen'` prints the designed screen layout.
  * **remove** ([`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – CSS selectors of elements to delete (navigation bars, cookie banners).
  * **keep_together** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – selectors that must not be split across pages.
  * **keep_with_next** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – selectors that must stay with the following content.
  * **on_overlap** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – what to do when text overlaps in the result: `'raise'`
    (`PdfTextOverlapError`), `'warn'`, or `'ignore'` (skips the check).
  * **overlap_min_frac** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – threshold passed to `text_overlaps`.
* **Return type:**
  [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)

### pdfdol.chromium.parse_margin(margin)

CSS-style margin (1 to 4 values; px, mm, cm, in, pt) -> (top, right, bottom, left) in px.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`float`](https://docs.python.org/3/builtins/functions.html#float), [`float`](https://docs.python.org/3/builtins/functions.html#float), [`float`](https://docs.python.org/3/builtins/functions.html#float), [`float`](https://docs.python.org/3/builtins/functions.html#float)]

### pdfdol.chromium.printable_width_px(page_format='A4', margin='12mm 10mm')

Width in CSS px of the area inside the margins.

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float)


# _autosummary/pdfdol.download.html.md

# pdfdol.download

Download PDF articles from markdown-formatted text.

Extracts `[title](url)` links from markdown and downloads the PDFs,
with validation (Content-Type check + %PDF magic byte check).

Main entry points:

```default
>>> download_articles(md_string, save_dir='~/Downloads')
>>> download_articles_by_section(md_string, rootdir='~/Downloads')
```

### Functions

| [`download_articles`](_autosummary/pdfdol.download.html.md#pdfdol.download.download_articles)(md_string[, save_dir, ...])   | Download articles from markdown-formatted text and save them as PDFs.   |
|--------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------|
| [`download_articles_by_section`](_autosummary/pdfdol.download.html.md#pdfdol.download.download_articles_by_section)(md_string[, ...])  | Download articles organized by markdown sections into subdirectories.   |

### pdfdol.download.download_articles(md_string, save_dir='/home/runner/Downloads', `*`, save_non_pdf=False, verbose=True)

Download articles from markdown-formatted text and save them as PDFs.

Extracts links matching `- **[title](url)**` and downloads the URL.
Only saves files whose Content-Type is `application/pdf` and whose
first bytes are `%PDF`.

* **Parameters:**
  * **md_string** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Markdown text containing `- **[title](url)**` links.
  * **save_dir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Directory to save downloaded PDFs. Defaults to `~/Downloads`.
  * **save_non_pdf** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – If True, save non-PDF responses with a `_non_pdf.html` suffix.
  * **verbose** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Print progress messages.
* **Returns:**
  * *list* – URLs that failed to download or were not valid PDFs.
  * *Tips*
  *  *—-*
  * *When your knowledge base has many files, consider aggregating them*
  * into a single PDF with `pdfdol.concat_pdfs`.

### pdfdol.download.download_articles_by_section(md_string, rootdir=None, save_non_pdf=False, `*`, section_marker='###')

Download articles organized by markdown sections into subdirectories.

Parses sections delimited by `section_marker` (default `###`) and
creates a subdirectory for each section, then downloads articles within
each section using [`download_articles()`](_autosummary/pdfdol.download.html.md#pdfdol.download.download_articles).

* **Parameters:**
  * **md_string** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Markdown text with sections and article links.
  * **rootdir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Root directory for section subdirectories. Defaults to `~/Downloads`.
  * **save_non_pdf** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to save non-PDF content.
  * **section_marker** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Regex pattern for section headings (default `###`).
* **Returns:**
  Section names as keys, lists of failed URLs as values.
* **Return type:**
  [*dict*](https://docs.python.org/3/builtins/stdtypes.html#dict)


# _autosummary/pdfdol.epub.html.md

# pdfdol.epub

Epub to PDF without Calibre, for epubs that are pages of images.

Music scores, comics and scanned books often ship as an epub whose XHTML files each wrap
one full-resolution page image. Calibre’s `ebook-convert` reflows such a book, and
PyMuPDF’s `convert_to_pdf` cuts the images across page breaks. This module reads the
book’s *structure* instead: the OPF spine gives the reading order, each spine document
names its image(s), and every image becomes one PDF page at its native pixel size. The
table of contents (EPUB 3 `nav` or EPUB 2 `ncx`) becomes the PDF outline.

- [`epub_images_to_pdf()`](_autosummary/pdfdol.epub.html.md#pdfdol.epub.epub_images_to_pdf) — the conversion: `path or bytes -> PDF bytes`.
- [`is_image_epub()`](_autosummary/pdfdol.epub.html.md#pdfdol.epub.is_image_epub) — whether an epub is mostly page images (a cheap check).
- [`epub_to_pdf()`](_autosummary/pdfdol.epub.html.md#pdfdol.epub.epub_to_pdf) — the image route when the epub is image-based, else Calibre.

Needs nothing beyond pdfdol’s own dependencies (reportlab embeds a JPEG as is, and
Pillow, which reportlab brings, decodes the rest). `backend="img2pdf"` (the `epub`
extra) is the lossless alternative for every format; `"auto"` uses it when installed.

```pycon
>>> _resolve("OEBPS/text/p1.xhtml", "../images/p%201.png")
'OEBPS/images/p 1.png'
```

### Functions

| [`epub_images_to_pdf`](_autosummary/pdfdol.epub.html.md#pdfdol.epub.epub_images_to_pdf)(source, \*[, outline, ...])   | An image-based epub (path or bytes) as PDF bytes: one image per page, in spine order.                                                                                                                                                                                                            |
|---------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`epub_to_pdf`](_autosummary/pdfdol.epub.html.md#pdfdol.epub.epub_to_pdf)(source, \*\*image_options)           | PDF bytes for an epub: pages of images through [`epub_images_to_pdf()`](_autosummary/pdfdol.epub.html.md#pdfdol.epub.epub_images_to_pdf), any other epub through Calibre's `ebook-convert` ([`pdfdol.tools.ebook_convert_to_pdf()`](_autosummary/pdfdol.tools.html.md#pdfdol.tools.ebook_convert_to_pdf)). |
| [`is_image_epub`](_autosummary/pdfdol.epub.html.md#pdfdol.epub.is_image_epub)(source, \*[, max_text_fraction])   | Whether *source* (path or bytes) is a book of page images rather than text.                                                                                                                                                                                                                      |
| [`read_layout`](_autosummary/pdfdol.epub.html.md#pdfdol.epub.read_layout)(source)                              | Read an epub's spine, image pages and table of contents (no image is decoded).                                                                                                                                                                                                                   |

### Classes

| [`EpubLayout`](_autosummary/pdfdol.epub.html.md#pdfdol.epub.EpubLayout)([pages, toc, first_page_of, ...])   | What the epub's structure says: its image pages and its contents.   |
|-------------------------------------------------------------------------------------------------|---------------------------------------------------------------------|
| [`ImagePage`](_autosummary/pdfdol.epub.html.md#pdfdol.epub.ImagePage)(path, document)                      | One image page: where it is in the zip, the document that names it. |

### *class* pdfdol.epub.EpubLayout(pages=list(), toc=list(), first_page_of=dict(), n_documents=0, n_text_documents=0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What the epub’s structure says: its image pages and its contents.

#### first_page_of *: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [int](https://docs.python.org/3/builtins/functions.html#int)]*

spine document path -> index of the first image page it holds

#### toc *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[int](https://docs.python.org/3/builtins/functions.html#int), [str](https://docs.python.org/3/builtins/stdtypes.html#str), [str](https://docs.python.org/3/builtins/stdtypes.html#str)]]*

`(depth, title, document path)`; depth 0 is a top-level entry

### *class* pdfdol.epub.ImagePage(path, document)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One image page: where it is in the zip, the document that names it.

### pdfdol.epub.epub_images_to_pdf(source, `*`, outline=True, backend='auto', dpi=None)

An image-based epub (path or bytes) as PDF bytes: one image per page, in spine order.

* **Parameters:**
  * **source** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes), [`bytearray`](https://docs.python.org/3/builtins/stdtypes.html#bytearray)]) – A path to the `.epub` or its bytes.
  * **outline** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Carry the epub’s table of contents (EPUB 3 `nav`, else EPUB 2 `ncx`)
    over as the PDF outline; entries that name no image page are left out.
  * **backend** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'auto'`, `'img2pdf'`, `'reportlab'`]) – `"reportlab"` (a pdfdol dependency; embeds a JPEG untouched, re-encodes
    other formats losslessly), `"img2pdf"` (the `epub` extra; embeds every
    format untouched), or `"auto"`: img2pdf when installed, else reportlab.
  * **dpi** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`float`](https://docs.python.org/3/builtins/functions.html#float)]) – Lay pages out at this resolution. Default: each image’s own, else 72
    (one pixel is one point), so a page is its image at native size.
* **Raises:**
  [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – when the epub holds no image pages (use Calibre for a text book).
* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)

### pdfdol.epub.epub_to_pdf(source, \*\*image_options)

PDF bytes for an epub: pages of images through [`epub_images_to_pdf()`](_autosummary/pdfdol.epub.html.md#pdfdol.epub.epub_images_to_pdf), any
other epub through Calibre’s `ebook-convert` ([`pdfdol.tools.ebook_convert_to_pdf()`](_autosummary/pdfdol.tools.html.md#pdfdol.tools.ebook_convert_to_pdf)).

* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)

### pdfdol.epub.is_image_epub(source, `*`, max_text_fraction=0.1)

Whether *source* (path or bytes) is a book of page images rather than text.

True when it has image pages and at most *max_text_fraction* of its spine documents
hold more than `DFLT_MAX_PAGE_TEXT_CHARS` characters of text.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### pdfdol.epub.read_layout(source)

Read an epub’s spine, image pages and table of contents (no image is decoded).

* **Return type:**
  [`EpubLayout`](_autosummary/pdfdol.epub.html.md#pdfdol.epub.EpubLayout)


# _autosummary/pdfdol.figures.html.md

# pdfdol.figures

Crop a figure or table out of a PDF by its caption, and locate a quoted passage.

Two things a caller illustrating a paper needs:

- `figure(pdf, "Figure 3:")` returns the figure as PNG bytes, found by its caption.
  `figure_box` says where it is (`FigureBox(page, box, source)`) without rendering it.
- `find_passage(pdf, quote)` returns the page and the boxes of a quoted passage, so it
  can be highlighted (`Passage(page, boxes, source)`).

Pages are 0-based (like the page lists `PdfFilesReader` gives; `checks.text_overlaps`
reports 1-based page numbers for people). Boxes are `(x0, y0, x1, y1)` in PDF points,
origin at the top left of the *unrotated* page, which is how PyMuPDF reports text and
drawings; `figure` converts for a rotated page when it renders.

How a figure is found, in order: the graphics above its caption, else short text blocks
above it (a figure drawn as text), else the graphics beside it (a side caption). Growth
from the caption joins graphics no more than `max_gap` apart, and never across another
caption or a body paragraph, so a figure does not swallow its neighbour. A table is the
table PyMuPDF detects next to its caption, else its horizontal rules (booktabs), else the
nearer graphics; `source` names which, and `"caption-only"` or `"fallback"` says
nothing better was found.

Scanned PDFs (a page covered by one image, its text layer made by OCR) are a known trap:
the text layer’s boxes can sit tens of pixels off the glyphs. `find_passage` detects
such pages and, unless it is given an `ocr_words` function to read word boxes off the
rendered pixels (`ocracy_words` is one, built on `ocracy`), returns the page with no
boxes rather than a highlight in the wrong place. A figure on a scanned page has no
drawings to find it by, and an OCR layer splits prose into one block per line, so it is
read off the pixels instead (`source="pixels"`, see `pixel_figure_box`): the ink
above the caption, up to the first prose or caption above it. Best effort still: the
`scan_strategy` keyword of `figure_box` takes another strategy, or `"layout"` to
treat the scan like any page.

Needs PyMuPDF, the `figures` extra of pdfdol, imported only when called. PyMuPDF is
AGPL-3.0: whoever distributes or serves pdfdol together with it takes on its terms.

The caption-matching rule (a caption is text that *starts* with the given caption, not a
mention of it, and not a longer label) needs no PDF to check:

```pycon
>>> _starts_caption("Figure 1: Growth of the thing", "Figure 1:")
True
>>> _starts_caption("Figure 10: Another one", "Figure 1")
False
>>> _starts_caption("TABLE II Results", "Table I")
False
>>> _starts_caption("As Figure 1: shows", "Figure 1:")
False
```

and neither does the matching `find_passage` uses (case, curly quotes, punctuation,
dashes and hyphens do not matter):

```pycon
>>> _match_tokens([("The", 1), ("AI’s", 2), ("repos-", 3), ("itories,", 4)], "ai's repositories")
[2, 3, 4]
```

### Functions

| [`figure`](_autosummary/pdfdol.figures.html.md#pdfdol.figures.figure)(pdf, caption, \*[, page, kind, zoom])    | The figure or table captioned `caption`, as PNG bytes.                                                                                                        |
|--------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`figure_box`](_autosummary/pdfdol.figures.html.md#pdfdol.figures.figure_box)(pdf, caption, \*[, page, kind, ...]) | Where the figure or table captioned `caption` is: `FigureBox(page, box, source)`.                                                                             |
| [`find_passage`](_autosummary/pdfdol.figures.html.md#pdfdol.figures.find_passage)(pdf, quote, \*[, page, ...])       | The page and boxes of `quote` in `pdf`, or None when it is not there.                                                                                         |
| [`is_scanned`](_autosummary/pdfdol.figures.html.md#pdfdol.figures.is_scanned)(page, \*[, coverage])                | Whether a PyMuPDF page is a scan: one image covers at least `coverage` of it.                                                                                 |
| [`ocracy_words`](_autosummary/pdfdol.figures.html.md#pdfdol.figures.ocracy_words)(png, \*\*ocr_kwargs)               | Word boxes of an image with `ocracy`: an `ocr_words` for `find_passage`.                                                                                      |
| [`pixel_figure_box`](_autosummary/pdfdol.figures.html.md#pdfdol.figures.pixel_figure_box)(page, caption_box, \*[, ...])  | The box of the figure above `caption_box` on a scanned PyMuPDF `page`, read off its pixels, without the caption; None when there is no ink above the caption. |

### Classes

| [`FigureBox`](_autosummary/pdfdol.figures.html.md#pdfdol.figures.FigureBox)(page, box, source)   | Where a figure or table is: its page, its box, and how the box was found.    |
|---------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| [`Passage`](_autosummary/pdfdol.figures.html.md#pdfdol.figures.Passage)(page, boxes, source)   | Where a quote was found: its page, its boxes, and where the boxes came from. |

### *class* pdfdol.figures.FigureBox(page, box, source)

Bases: [`NamedTuple`](https://docs.python.org/3/library/typing.html#typing.NamedTuple)

Where a figure or table is: its page, its box, and how the box was found.

`source` is one of `"graphics"`, `"text"` (a figure drawn as text), `"beside"`
(a side caption), `"pixels"` (the ink above the caption on a scanned page), `"table"` (a table PyMuPDF detected), `"rules"` (a booktabs
table), `"caption-only"` (nothing found next to the caption) or `"fallback"` (a
share of the page below a table caption).

#### box *: [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)*

Alias for field number 1

#### page *: [int](https://docs.python.org/3/builtins/functions.html#int)*

Alias for field number 0

#### source *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Alias for field number 2

### *class* pdfdol.figures.Passage(page, boxes, source)

Bases: [`NamedTuple`](https://docs.python.org/3/library/typing.html#typing.NamedTuple)

Where a quote was found: its page, its boxes, and where the boxes came from.

`source` is `"text"` (the PDF’s text layer, the whole quote), `"text-head"`
(only the quote’s first words matched), `"ocr"` (OCR of the rendered page),
`"ocr-head"` (OCR, the first words only), or
`"none"` (a scanned page whose text layer holds the quote but whose boxes cannot be
trusted, and OCR was not given or did not find it): then `boxes` is empty.

#### boxes *: [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)*

Alias for field number 1

#### page *: [int](https://docs.python.org/3/builtins/functions.html#int)*

Alias for field number 0

#### source *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Alias for field number 2

### pdfdol.figures.figure(pdf, caption, `*`, page=None, kind=None, zoom=4.0, \*\*box_kwargs)

The figure or table captioned `caption`, as PNG bytes.

`zoom` scales the rendering (1.0 is 72 dpi; the default 4.0 is 288 dpi). Every other
keyword is passed to `figure_box`, which says how the box is found.

```pycon
>>> png = figure("paper.pdf", "Figure 3:")
>>> png = figure("paper.pdf", "Table 2")  # a table: kind is inferred
```

* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)

### pdfdol.figures.figure_box(pdf, caption, `*`, page=None, kind=None, with_caption=True, margin=6.0, max_up=0.65, max_gap=40.0, table_height=0.35, rule_gap=0.3, body_words=25, scan_strategy='pixels')

Where the figure or table captioned `caption` is: `FigureBox(page, box, source)`.

* **Parameters:**
  * **pdf** – path, bytes, file object, or an open PyMuPDF document.
  * **caption** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – the start of the caption, e.g. `"Figure 3:"` or `"Table 2"`.
    Matched case-insensitively at the start of a text block or line, and only where
    the label reads as a caption (“Table 2 shows” and “Table 2)” are prose). Of several
    matches, the first whose figure or table is found is used.
  * **page** ([`int`](https://docs.python.org/3/builtins/functions.html#int) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – 0-based page to look on; every page when None.
  * **kind** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – `"figure"` or `"table"`; when None, `"table"` if the caption starts
    with “Tab”, else `"figure"`.
  * **with_caption** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – include the caption in the box. Without it, a caption with
    nothing found next to it raises `LookupError` (there is no figure to return).
  * **margin** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – white space (points) kept around the box.
  * **max_up** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – how far from the caption, as a fraction of the page height, a figure’s
    graphics may reach.
  * **max_gap** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – gap (points) that separates a figure from other graphics.
  * **table_height** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – fraction of the page taken below a table caption when nothing is
    found next to it (`source="fallback"`).
  * **rule_gap** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – fraction of the page height two consecutive rules of one table may be
    apart.
  * **body_words** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – a text block with at least this many words is body text: a figure
    never grows across it.
  * **scan_strategy** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]) – how a figure on a scanned page (see `is_scanned`) is found:
    `"pixels"` (`pixel_figure_box`, `source="pixels"`), `"layout"` (as on any
    page), or a callable with `pixel_figure_box`’s signature. It runs only when
    the layout finds no graphics for the figure (a scan has none to find; a page
    with drawings over a page-sized image keeps its `"graphics"` box), and when
    it finds nothing the layout’s result stands. Tables are always found from the
    layout.
* **Raises:**
  * [**LookupError**](https://docs.python.org/3/builtins/exceptions.html#LookupError) – no caption starts with `caption` (or, `with_caption=False`,
    nothing was found next to it).
  * [**IndexError**](https://docs.python.org/3/builtins/exceptions.html#IndexError) – `page` is not a page of the PDF.
* **Return type:**
  [`FigureBox`](_autosummary/pdfdol.figures.html.md#pdfdol.figures.FigureBox)

### pdfdol.figures.find_passage(pdf, quote, `*`, page=None, ocr_words=None, ocr_zoom=3.0, scan_coverage=0.8, head_words=6)

The page and boxes of `quote` in `pdf`, or None when it is not there.

Matches the quote against the page’s words by their letters and digits, so case,
curly quotes, punctuation, dashes and hyphens (compounds, and words broken at a line
end) do not matter. Every page is
searched for the whole quote before any is searched for its first `head_words`
words (`source="text-head"`). On a scanned page (images cover `scan_coverage`
of it) the text layer’s boxes are not trusted: they are read off the rendered page
with `ocr_words` when given (accepted only if the OCR’d words spell the quote),
else the page is returned with no boxes (`source="none"`). With `ocr_words`, a
scanned page with no text layer at all is OCR’d too (only those: OCR is slow).

* **Parameters:**
  * **pdf** – path, bytes, file object, or an open PyMuPDF document.
  * **quote** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – the text to find.
  * **page** ([`int`](https://docs.python.org/3/builtins/functions.html#int) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – 0-based page to look on; every page when None.
  * **ocr_words** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)], [`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)]] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – `png_bytes -> [(word, (x0, y0, x1, y1)), ...]` in pixels of that
    image, for scanned pages. `ocracy_words` is one.
  * **ocr_zoom** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – rendering scale of the page given to `ocr_words`.
* **Return type:**
  [`Passage`](_autosummary/pdfdol.figures.html.md#pdfdol.figures.Passage) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

```pycon
>>> p = find_passage("paper.pdf", "the results hold across models")
>>> p.page, p.boxes[0]
(4, (72.0, 310.2, 523.1, 322.0))
```

### pdfdol.figures.is_scanned(page, `*`, coverage=0.8)

Whether a PyMuPDF page is a scan: one image covers at least `coverage` of it.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### pdfdol.figures.ocracy_words(png, \*\*ocr_kwargs)

Word boxes of an image with `ocracy`: an `ocr_words` for `find_passage`.

Uses `ocracy`’s default backend unless `backend=` is given. A backend that reports
only lines has each line split into words, with boxes in proportion to their length.
Needs `ocracy` and an OCR backend.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)

### pdfdol.figures.pixel_figure_box(page, caption_box, `*`, max_up=0.65, max_gap=40.0, body_words=25, zoom=2.0, ink=128)

The box of the figure above `caption_box` on a scanned PyMuPDF `page`, read off
its pixels, without the caption; None when there is no ink above the caption.

The page is rendered in gray above the caption and cut into bands of rows holding
ink. The figure is the bands climbed from the caption upwards, each within
`max_gap` points of the last, up to the first that is text: another caption or a
prose line in the text layer, or a run of printed lines in the pixels (a band one
line tall that inks most of its span, under a full line). Boxes, arrows and labels
inside a figure are ink like any other, so a figure of separate boxes comes whole.
The default `scan_strategy` of `figure_box`; its signature is the one a
replacement takes (`page, caption_box, *, max_up, max_gap`).

* **Parameters:**
  * **page** – a PyMuPDF page; its rotation must be 0 (else None: use the layout).
  * **caption_box** ([`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)) – the caption’s `(x0, y0, x1, y1)`, from the page’s text layer.
  * **zoom** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – rendering scale (2.0 is 144 dpi).
  * **ink** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – gray level (0 to 255) below which a pixel is ink.
* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple) | [`None`](https://docs.python.org/3/builtins/constants.html#None)


# _autosummary/pdfdol.tools.html.md

# pdfdol.tools

Pdf Tools.

### Functions

| `add_css`(html_text[, css])                                                                         |                                                                                                                                 |
|-----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------|
| [`any_to_pdf_bytes`](_autosummary/pdfdol.tools.html.md#pdfdol.tools.any_to_pdf_bytes)(src, \*[, src_kind])              | Convert any source (string, bytes, file path, URL, HTML, etc.) to PDF bytes.                                                    |
| [`concat_pdf_bytes`](_autosummary/pdfdol.tools.html.md#pdfdol.tools.concat_pdf_bytes)(list_of_pdf_bytes, \*[, ...])     | Concatenate multiple PDF bytes into a single PDF bytes.                                                                         |
| [`concat_pdf_files`](_autosummary/pdfdol.tools.html.md#pdfdol.tools.concat_pdf_files)(pdf_filepaths[, save_filepath])   | Concatenate multiple PDF files into a single PDF file.                                                                          |
| [`concat_pdf_readers`](_autosummary/pdfdol.tools.html.md#pdfdol.tools.concat_pdf_readers)(pdf_readers, \*[, titles, ...]) | Concatenate multiple PdfReader objects into a single PdfWriter object.                                                          |
| [`concat_pdfs`](_autosummary/pdfdol.tools.html.md#pdfdol.tools.concat_pdfs)(pdf_source[, save_filepath, ...])      | Concatenate multiple PDFs and/or images given as a mapping of filepaths to bytes.                                               |
| [`ebook_convert_to_pdf`](_autosummary/pdfdol.tools.html.md#pdfdol.tools.ebook_convert_to_pdf)(source, \*[, extension, ...]) | Convert a file to PDF using Calibre's `ebook-convert`.                                                                          |
| [`find_ebook_convert`](_autosummary/pdfdol.tools.html.md#pdfdol.tools.find_ebook_convert)()                               | Find the `ebook-convert` binary from Calibre.                                                                                   |
| [`get_format_converter`](_autosummary/pdfdol.tools.html.md#pdfdol.tools.get_format_converter)(extension)                    | Get the registered PDF converter for a file extension.                                                                          |
| [`get_pdf`](_autosummary/pdfdol.tools.html.md#pdfdol.tools.get_pdf)(src[, egress, src_kind, engine, ...])      | Convert the given source to a PDF (bytes) and process it using the specified egress.                                            |
| [`key_and_value_to_pdf_bytes`](_autosummary/pdfdol.tools.html.md#pdfdol.tools.key_and_value_to_pdf_bytes)(key, value)             | Convert a key-value pair to PDF bytes, using the key's file extension to select a converter from the format converter registry. |
| `markdown_to_pdf`(md_src[, egress, ...])                                                            |                                                                                                                                 |
| [`pdf_to_metadata`](_autosummary/pdfdol.tools.html.md#pdfdol.tools.pdf_to_metadata)(pdf_src)                           | Extract metadata from a PDF source.                                                                                             |
| [`pdf_to_title`](_autosummary/pdfdol.tools.html.md#pdfdol.tools.pdf_to_title)(pdf_src)                              | Extract the document title from a PDF source.                                                                                   |
| [`register_format_converter`](_autosummary/pdfdol.tools.html.md#pdfdol.tools.register_format_converter)(extensions, ...[, ...])  | Register a PDF converter function for one or more file extensions.                                                              |
| [`supported_extensions`](_autosummary/pdfdol.tools.html.md#pdfdol.tools.supported_extensions)()                             | Return file extensions that have registered PDF converters.                                                                     |

### pdfdol.tools.any_to_pdf_bytes(src, `*`, src_kind=None)

Convert any source (string, bytes, file path, URL, HTML, etc.) to PDF bytes.

This is a convenience function that uses get_pdf with egress=None to always
return PDF bytes regardless of the source type.

* **Parameters:**
  * **src** – Source content - can be a file path, URL, HTML string, markdown,
    image bytes, etc.
  * **src_kind** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'url'`, `'html'`, `'file'`, `'md'`, `'markdown'`, `'text'`, `'image'`, `'ebook'`]) – Optional hint about the source type. If not provided, it will
    be determined heuristically.
* **Returns:**
  PDF bytes
* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)

### Examples

```pycon
>>> # Convert image bytes to PDF
>>> image_bytes = open('image.png', 'rb').read()
>>> pdf_bytes = any_to_pdf_bytes(image_bytes)
```

```pycon
>>> # Convert HTML string to PDF
>>> html = "<h1>Hello World</h1>"
>>> pdf_bytes = any_to_pdf_bytes(html, src_kind="html")
```

### pdfdol.tools.concat_pdf_bytes(list_of_pdf_bytes, `*`, titles=None, metadata_title=None)

Concatenate multiple PDF bytes into a single PDF bytes.

`titles` (one per input) adds a bookmark at each input’s first page, and
`metadata_title` sets the document title; see [`concat_pdf_readers()`](_autosummary/pdfdol.tools.html.md#pdfdol.tools.concat_pdf_readers).

* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)

### pdfdol.tools.concat_pdf_files(pdf_filepaths, save_filepath='combined.pdf')

Concatenate multiple PDF files into a single PDF file.

### pdfdol.tools.concat_pdf_readers(pdf_readers, `*`, titles=None, metadata_title=None)

Concatenate multiple PdfReader objects into a single PdfWriter object.

With `titles` (one per input, in order) an outline item (bookmark) is added
at the first page of each input; `metadata_title` sets the document title.

```pycon
>>> import io
>>> w = pypdf.PdfWriter(); _ = w.add_blank_page(100, 100)
>>> buf = io.BytesIO(); _ = w.write(buf)
>>> readers = [pypdf.PdfReader(io.BytesIO(buf.getvalue())) for _ in range(2)]
>>> out = concat_pdf_readers(readers, titles=["A", "B"], metadata_title="T")
```

Read the bookmarks back from the written bytes: on the unwritten writer, pypdf 6
resolves a bookmark to the first of two identical pages.

```pycon
>>> buf = io.BytesIO(); _ = out.write(buf)
>>> back = pypdf.PdfReader(buf)
>>> [(o.title, back.get_destination_page_number(o)) for o in back.outline]
[('A', 0), ('B', 1)]
```

* **Return type:**
  `PdfWriter`

### pdfdol.tools.concat_pdfs(pdf_source, save_filepath=False, `*`, filter_extensions=False, key_order=None, skip_errors=False, toc=False, doc_header=None, outline=False, image_page_size=None, title=None, \*\*kwargs)

Concatenate multiple PDFs and/or images given as a mapping of filepaths to bytes.

#### TIP
Pdfs are aggregated in the order of the mapping’s iteration order.
If you need these to be in a specific order, you can use the key_order argument
to sort the mapping, specifying either a callable that will be called on the keys
to sort them, or specifying an iterable of keys in the desired order.
Both the ordering function and the explicit list can also be used to filter
out some keys.

* **Parameters:**
  * **pdf_source** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`Iterable`](https://docs.python.org/3/library/typing.html#typing.Iterable)[[`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)], [`Mapping`](https://docs.python.org/3/library/typing.html#typing.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)]]) – Mapping of filepaths to pdf bytes or an iterable of pdf bytes
  * **save_filepath** – Filepath to save the concatenated pdf.
    If `True`, the save_filepath will be taken from the rootdir of the pdf_source
    that attribute exists, and no file of that name (+’.pdf’) exists.
    If `False`, the pdf bytes are returned.
  * **filter_extensions** – If True, only files with recognized extensions
    (‘.pdf’, ‘.png’, ‘.jpg’, ‘.jpeg’, ‘.bmp’, ‘.gif’, ‘.tiff’, in any case) are
    considered
  * **key_order** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable), [`Iterable`](https://docs.python.org/3/library/typing.html#typing.Iterable)]) – Callable (a sort key, applied to each key; the builtin `sorted`
    means plain ascending order) or iterable of keys to sort the mapping
  * **toc** – Add a contents page whose lines link to each document. `True`, or a
    renderer callable (see `pdfdol.bundle.bundle_pdf_bytes`). Uses reportlab.
  * **doc_header** – Text of a band added above each document’s first page (so no
    content is covered): `True` for the key, a format string with `{key}`,
    `{start_page}`, `{n_pages}`, or a callable `key -> str`. Uses reportlab.
  * **outline** – Add one bookmark per document.
  * **image_page_size** – Fit and center each image on a page of this size
    (`'A4'`, `'letter'`, … or `(w, h)` points; landscape for wide images)
    instead of a page sized from its pixels. `None`: current behavior.
  * **title** – PDF title metadata (and contents page title).
* **Return type:**
  [*str*](https://docs.python.org/3/builtins/stdtypes.html#str) | [*bytes*](https://docs.python.org/3/builtins/stdtypes.html#bytes)

The `toc`, `doc_header`, `outline` and `title` options are implemented in
`pdfdol.bundle.bundle_pdf_bytes`, which you can call directly on converted pdfs.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)
* **Returns:**
  The save_filepath if it was specified, otherwise the concatenated pdf bytes

```pycon
>>> s = Files('~/Downloads/')
>>> pdf_bytes = concat_pdfs(s, save_filepath=False, key_order=sorted)
```

### pdfdol.tools.ebook_convert_to_pdf(source, `*`, extension=None, ebook_convert_path=None)

Convert a file to PDF using Calibre’s `ebook-convert`.

Requires Calibre to be installed ([https://calibre-ebook.com/download](https://calibre-ebook.com/download)).

* **Parameters:**
  * **source** – File path (str/Path) or file content (bytes).
  * **extension** – File extension hint (e.g. `'.epub'`).  Required when
    *source* is bytes; auto-detected from file path otherwise.
  * **ebook_convert_path** – Explicit path to the `ebook-convert` binary.
    Auto-detected if not provided.
* **Returns:**
  PDF content.
* **Return type:**
  [*bytes*](https://docs.python.org/3/builtins/stdtypes.html#bytes)
* **Raises:**
  * [**FileNotFoundError**](https://docs.python.org/3/builtins/exceptions.html#FileNotFoundError) – If ebook-convert is not installed.
  * [**RuntimeError**](https://docs.python.org/3/builtins/exceptions.html#RuntimeError) – If the conversion fails.

### pdfdol.tools.find_ebook_convert()

Find the `ebook-convert` binary from Calibre.

Checks the system PATH first, then common platform-specific install
locations (macOS `Calibre.app`, Windows `Program Files`).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)
* **Returns:**
  Path to the binary, or `None` if not found.

### pdfdol.tools.get_format_converter(extension)

Get the registered PDF converter for a file extension.

Checks the built-in registry first.  For extensions supported by
Calibre’s `ebook-convert` (but not natively by pdfdol), returns an
ebook-convert-based converter on the fly.

* **Parameters:**
  **extension** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – File extension (e.g. `'.epub'` or `'epub'`).
* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable) | [`None`](https://docs.python.org/3/builtins/constants.html#None)
* **Returns:**
  Converter callable, or `None` if the format is not supported.

### pdfdol.tools.get_pdf(src, egress=None, `*`, src_kind=None, engine=None, options=None, toc=None, cover=None, css=None, configuration=None, cover_first=False, verbose=False, \*\*kwargs)

Convert the given source to a PDF (bytes) and process it using the specified egress.

The source (src) can be:

> - a URL (e.g. “[https://example.com](https://example.com)”)
> - an HTML string
> - a file path to an HTML file

The egress parameter determines how the PDF bytes are returned:

> - If None, returns the PDF as bytes.
> - If a string, treats it as a file path where the PDF is saved.
> - If a callable, applies it to the PDF bytes and returns its result.
>   For example, you may want to specify egress=pypdf.PdfReader to get an object
>   that provides an interface of all PDF components, or you might want to
>   upload the PDF to a cloud storage service.

The src_kind parameter allows explicit specification of the source kind (“url”, “html”, or “file”).
If not provided, it is determined heuristically using \_resolve_src_kind.

* **Parameters:**
  * **src** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The source to convert.
  * **egress** ([`None`](https://docs.python.org/3/builtins/constants.html#None) | [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)) – How to handle the PDF bytes.
  * **src_kind** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'url'`, `'html'`, `'file'`, `'md'`, `'markdown'`, `'text'`, `'image'`, `'ebook'`]) – Explicit source kind; if omitted, determined automatically.
  * **engine** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[[`None`](https://docs.python.org/3/builtins/constants.html#None), `'chromium'`]) – `None` (default engines) or `"chromium"`: print a web page designed
    for the screen (grid, flex, sticky headers, scripts) with headless Chromium,
    then check the result for overlapping text. Applies to url/html/file sources;
    extra keyword arguments go to `pdfdol.chromium.html_to_pdf_w_chromium`.
  * **options** – (optional) dict with wkhtmltopdf options, with or w/o ‘–’. They are added
    to the defaults (`dflt_pdfkit_kwargs`: UTF-8, A4, margins of 10 mm) and win
    over them; `None` leaves a default out.
  * **toc** – (optional) dict with toc-specific wkhtmltopdf options, with or w/o ‘–’
  * **cover** – (optional) string with url/filename with a cover html page
  * **css** – (optional) string with path to css file which will be added to a single input file
  * **configuration** – (optional) instance of pdfkit.configuration.Configuration()
  * **cover_first** – (optional) if True, cover always precedes TOC
  * **verbose** – (optional) By default ‘–quiet’ is passed to all calls, set this to False to get wkhtmltopdf output to stdout.
* **Returns:**
  The PDF bytes, or the result of processing them via the egress callable.
* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes) | [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)

### Examples

# Example with a URL:
pdf_data = get_pdf(”[https://pypi.org](https://pypi.org)”, src_kind=”url”)
print(“Got PDF data of length:”, len(pdf_data))

# Example with HTML content:
html_content = “<html><body><h1>Hello, PDF!</h1></body></html>”
pdf_data = get_pdf(html_content, src_kind=”html”)
print(“Got PDF data of length:”, len(pdf_data))

# Example saving to file:
filepath = get_pdf(”[https://pypi.org](https://pypi.org)”, egress=”output.pdf”, src_kind=”url”)
print(“PDF saved to:”, filepath)

### pdfdol.tools.key_and_value_to_pdf_bytes(key, value)

Convert a key-value pair to PDF bytes, using the key’s file extension to
select a converter from the format converter registry.

* **Parameters:**
  * **key** – The key (usually a filename) whose extension determines the converter.
  * **value** – The value (usually bytes) to convert.
* **Returns:**
  PDF bytes
* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)
* **Raises:**
  [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If the file type is unsupported or conversion fails.

### pdfdol.tools.pdf_to_metadata(pdf_src)

Extract metadata from a PDF source.

* **Parameters:**
  **pdf_src** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes), `PdfReader`]) – Can be a file path (str), PDF bytes, or a PdfReader object
* **Returns:**
  Dictionary containing metadata fields (title, author, subject, etc.)
  : Returns empty dict if no metadata or an error occurs.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### Examples

```pycon
>>> from pathlib import Path
>>> from pdfdol.tests.utils_for_testing import get_test_pdf_folder
>>> test_folder = Path(get_test_pdf_folder())
>>> pdf_path = test_folder / "sample_with_title.pdf"
>>> metadata = pdf_to_metadata(str(pdf_path))
>>> metadata.get('Title')
'Sample PDF with Title'
>>> metadata.get('Author')
'Test Author'
```

### pdfdol.tools.pdf_to_title(pdf_src)

Extract the document title from a PDF source.

* **Parameters:**
  **pdf_src** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes), `PdfReader`]) – Can be a file path (str), PDF bytes, or a PdfReader object
* **Returns:**
  The title from the metadata, or None if not found or an error occurs.
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### Examples

```pycon
>>> from pathlib import Path
>>> from pdfdol.tests.utils_for_testing import get_test_pdf_folder
>>> test_folder = Path(get_test_pdf_folder())
>>> # Test with file path
>>> pdf_path = test_folder / "sample_with_title.pdf"
>>> pdf_to_title(str(pdf_path))
'Sample PDF with Title'
>>> # Test with bytes
>>> pdf_bytes = pdf_path.read_bytes()
>>> pdf_to_title(pdf_bytes)
'Sample PDF with Title'
>>> # Test with PdfReader
>>> reader = pypdf.PdfReader(str(pdf_path))
>>> pdf_to_title(reader)
'Sample PDF with Title'
>>> # Test with no title
>>> pdf_path_no_title = test_folder / "sample_pdf_1.pdf"
>>> pdf_to_title(str(pdf_path_no_title)) is None
True
```

### pdfdol.tools.register_format_converter(extensions, converter, `*`, force=False)

Register a PDF converter function for one or more file extensions.

* **Parameters:**
  * **extensions** – File extension(s) to register (e.g. `'.epub'` or
    `['.epub', '.mobi']`).
  * **converter** – Callable that takes a source (filepath str or content bytes)
    and returns PDF bytes.
  * **force** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – If True, overwrite any existing converter for these extensions.

### pdfdol.tools.supported_extensions()

Return file extensions that have registered PDF converters.

Includes natively supported extensions and, when Calibre’s ebook-convert
is installed, additional ebook and document format extensions.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)]


# _autosummary/pdfdol.util.html.md

# pdfdol.util

Utils for pdfdol

### Functions

| [`add_affix`](_autosummary/pdfdol.util.html.md#pdfdol.util.add_affix)(string, \*[, prefix, suffix])       | Add a suffix and/or prefix to a filepath.                                                                                                   |
|------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------|
| [`affix_source_if_target_not_given`](_autosummary/pdfdol.util.html.md#pdfdol.util.affix_source_if_target_not_given)(src[, ...])  | If target is None, affix the source filepath and return it.                                                                                 |
| [`ensure_pages`](_autosummary/pdfdol.util.html.md#pdfdol.util.ensure_pages)(pages)                           | Ensure that pages are given as a sequence of PageObject objects.                                                                            |
| [`filter_suffixes_any_case`](_autosummary/pdfdol.util.html.md#pdfdol.util.filter_suffixes_any_case)(\*suffixes)          | Make a function that keeps the keys of a mapping that end with one of `suffixes`, in any case.                                              |
| [`has_graphics`](_autosummary/pdfdol.util.html.md#pdfdol.util.has_graphics)(page)                            | Whether a page shows something else than text: an image, a drawing, or an annotation other than a link (a signature, a stamp, handwriting). |
| [`is_page_empty`](_autosummary/pdfdol.util.html.md#pdfdol.util.is_page_empty)(page[, min_n_characters, ...])  | Whether a PDF page has fewer than `min_n_characters` characters of text, and no image or drawing either.                                    |
| [`remove_empty_pages`](_autosummary/pdfdol.util.html.md#pdfdol.util.remove_empty_pages)(pages[, output_path, ...]) | Remove empty pages from a PDF file: those with no text, image or drawing.                                                                   |

### pdfdol.util.add_affix(string, `*`, prefix=None, suffix=None)

Add a suffix and/or prefix to a filepath.

```pycon
>>> add_affix('file.pdf', prefix='new_', suffix='_for_you')
'new_file_for_you.pdf'
```

### pdfdol.util.affix_source_if_target_not_given(src, target=None, `*`, prefix=None, suffix=None)

If target is None, affix the source filepath and return it.

```pycon
>>> affix_source_if_target_not_given(
...     'file.pdf', 'target_exists', prefix='new_', suffix='_for_you'
... )
'target_exists'
>>> affix_source_if_target_not_given(
...     'file.pdf', None, prefix='new_', suffix='_for_you'
... )
'new_file_for_you.pdf'
```

### pdfdol.util.ensure_pages(pages)

Ensure that pages are given as a sequence of PageObject objects.

* **Return type:**
  [`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[`PageObject`]

### pdfdol.util.filter_suffixes_any_case(\*suffixes)

Make a function that keeps the keys of a mapping that end with one of `suffixes`,
in any case.

```pycon
>>> is_pdf = filter_suffixes_any_case(".pdf")
>>> list(is_pdf({"a.pdf": 1, "Z.PDF": 2, "notes.txt": 3}))
['a.pdf', 'Z.PDF']
```

A key that names no file (a number, say) is a `TypeError`: nothing is left out
without a word.

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)

### pdfdol.util.has_graphics(page)

Whether a page shows something else than text: an image, a drawing, or an
annotation other than a link (a signature, a stamp, handwriting).

A page too damaged to tell counts as one that does.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### pdfdol.util.is_page_empty(page, min_n_characters=1, `*`, text_only=False)

Whether a PDF page has fewer than `min_n_characters` characters of text, and
no image or drawing either.

A scanned page has no text that can be read, but it is not empty. The scan of a blank
sheet is an image like any other, so it is not empty either. Text that is there but
reads as nothing but spaces does not count. With `text_only=True`
images and drawings are not looked at.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### pdfdol.util.remove_empty_pages(pages, output_path=None, `*`, page_is_empty=None, suppress_warnings=True)

Remove empty pages from a PDF file: those with no text, image or drawing.

`page_is_empty` decides which pages go; the default is [`is_page_empty()`](_autosummary/pdfdol.util.html.md#pdfdol.util.is_page_empty). To
remove every page without text, pictures included, pass
`functools.partial(is_page_empty, text_only=True)`.


# ai-agents.html.md

# For AI agents

`pdfdol` ships artifacts for coding agents alongside its code. This page lists
them, says where each lives in the repository, and points at the
machine-readable copies of this documentation.

## Skills

Skills are folders holding a `SKILL.md` (the [Agent Skills](https://agentskills.io) format): a description that tells an agent when to use it and a body with the procedure. Install one into your agent with `gh skill` (any host: `--agent claude-code`, `copilot`, `cursor`, `codex`, `gemini`), or use the copy bundled in the wheel.

### `pdfdol-convert`

Convert files, URLs, or raw content to PDF using pdfdol. Use this skill whenever the user wants to convert documents to PDF format – including EPUB, MOBI, DOCX, ODT, HTML, Markdown, images, URLs, or any other file format to PDF. Also use when the user asks about what formats can be converted to PDF, wants to register custom format converters, or needs to check whether Calibre/ebook-convert is available. Triggers on: “convert to pdf”, “make a pdf from”, “epub to pdf”, “save as pdf”, “export to pdf”, “pdf from url”, “screenshot to pdf”, “image to pdf”, “docx to pdf”.

```bash
gh skill install i2mint/pdfdol pdfdol-convert --agent claude-code
```

Source: [`pdfdol/data/skills/pdfdol-convert`](https://github.com/i2mint/pdfdol/tree/HEAD/pdfdol/data/skills/pdfdol-convert) (bundled with the pip package).

### `pdfdol-read`

Read, extract text from, and process PDF files using pdfdol. Use this skill whenever the user wants to extract text from PDFs, read PDF metadata (title, author), access a folder of PDFs as a dict-like store, concatenate or merge multiple PDFs, or do batch PDF operations. Triggers on: “extract text from pdf”, “read pdf”, “pdf to text”, “get pdf title”, “merge pdfs”, “combine pdfs”, “concatenate pdfs”, “pdf metadata”, “pdf folder”, “pdf store”, “batch pdf”.

```bash
gh skill install i2mint/pdfdol pdfdol-read --agent claude-code
```

Source: [`pdfdol/data/skills/pdfdol-read`](https://github.com/i2mint/pdfdol/tree/HEAD/pdfdol/data/skills/pdfdol-read) (bundled with the pip package).

The bundled skills are also on disk after `pip install pdfdol`, under the package’s `data/skills/` directory; link them into an agent without network access with `skill link-skills <that directory>`.

## Instruction files

Files agents read before working in this repository.

- [`.claude/CLAUDE.md`](https://github.com/i2mint/pdfdol/tree/HEAD/.claude/CLAUDE.md): read by Claude Code

## Machine-readable documentation

This site publishes the same documentation in forms that fit an agent’s context window:

- [`llms.txt`](https://i2mint.github.io/pdfdol/llms.txt): an index of every page with a one-line description ([llms.txt](https://llmstxt.org) format)
- [`pdfdol.md`](https://i2mint.github.io/pdfdol/pdfdol.md): the whole documentation as one Markdown file
- `<page>.html.md`: a rendered Markdown twin of every page, advertised from each page’s `<head>` with `<link rel="alternate" type="text/markdown">`
- [`objects.inv`](https://i2mint.github.io/pdfdol/objects.inv): the Sphinx inventory: a symbol-to-URL index (`sphobjinv convert plain objects.inv -`)


# about-this-build.html.md

# About this build

This documentation was built on **2026-12-29 20:37 UTC** from commit 8c9f5c8 on branch master, for **pdfdol 0.1.43** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 8c9f5c8485fda82e067e665e03a224f978dad3f5 |
| Branch              | master                                   |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/i2mint/pdfdol         |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | i2mint/pdfdol                                                                 |
| Run          | 52608601867                                                                   |
| Ref          | refs/heads/master                                                             |
| Event commit | 8c9f5c8485fda82e067e665e03a224f978dad3f5 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.36  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                                         |
|---------------|-----------------------------------------|
| theme         | auto (Sphinx theme pydata_sphinx_theme) |
| accent        | #006883                                 |
| api_generator | autosummary                             |
| ignore        | tests/, scrap/, examples/               |
| agent_outputs | true                                    |
| aggregates    | md                                      |
| ai_artifacts  | true                                    |

## Package on PyPI

Latest release: 0.1.43, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/i2mint/pdfdol && cd pdfdol
git checkout 8c9f5c8485fda82e067e665e03a224f978dad3f5
pip install "epythet==0.2.36"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).


