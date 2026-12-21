# pdfdol.epub

Epub to PDF without Calibre, for epubs that are pages of images.

Music scores, comics and scanned books often ship as an epub whose XHTML files each wrap
one full-resolution page image. Calibre’s `ebook-convert` reflows such a book, and
PyMuPDF’s `convert_to_pdf` cuts the images across page breaks. This module reads the
book’s *structure* instead: the OPF spine gives the reading order, each spine document
names its image(s), and every image becomes one PDF page at its native pixel size. The
table of contents (EPUB 3 `nav` or EPUB 2 `ncx`) becomes the PDF outline.

- [`epub_images_to_pdf()`](#pdfdol.epub.epub_images_to_pdf) — the conversion: `path or bytes -> PDF bytes`.
- [`is_image_epub()`](#pdfdol.epub.is_image_epub) — whether an epub is mostly page images (a cheap check).
- [`epub_to_pdf()`](#pdfdol.epub.epub_to_pdf) — the image route when the epub is image-based, else Calibre.

Needs nothing beyond pdfdol’s own dependencies (reportlab embeds a JPEG as is, and
Pillow, which reportlab brings, decodes the rest). `backend="img2pdf"` (the `epub`
extra) is the lossless alternative for every format; `"auto"` uses it when installed.

```pycon
>>> _resolve("OEBPS/text/p1.xhtml", "../images/p%201.png")
'OEBPS/images/p 1.png'
```

### Functions

| [`epub_images_to_pdf`](#pdfdol.epub.epub_images_to_pdf)(source, \*[, outline, ...])   | An image-based epub (path or bytes) as PDF bytes: one image per page, in spine order.                                                                                                                                                                                                            |
|---------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`epub_to_pdf`](#pdfdol.epub.epub_to_pdf)(source, \*\*image_options)           | PDF bytes for an epub: pages of images through [`epub_images_to_pdf()`](#pdfdol.epub.epub_images_to_pdf), any other epub through Calibre's `ebook-convert` ([`pdfdol.tools.ebook_convert_to_pdf()`](pdfdol.tools.html.md#pdfdol.tools.ebook_convert_to_pdf)). |
| [`is_image_epub`](#pdfdol.epub.is_image_epub)(source, \*[, max_text_fraction])   | Whether *source* (path or bytes) is a book of page images rather than text.                                                                                                                                                                                                                      |
| [`read_layout`](#pdfdol.epub.read_layout)(source)                              | Read an epub's spine, image pages and table of contents (no image is decoded).                                                                                                                                                                                                                   |

### Classes

| [`EpubLayout`](#pdfdol.epub.EpubLayout)([pages, toc, first_page_of, ...])   | What the epub's structure says: its image pages and its contents.   |
|-------------------------------------------------------------------------------------------------|---------------------------------------------------------------------|
| [`ImagePage`](#pdfdol.epub.ImagePage)(path, document)                      | One image page: where it is in the zip, the document that names it. |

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

PDF bytes for an epub: pages of images through [`epub_images_to_pdf()`](#pdfdol.epub.epub_images_to_pdf), any
other epub through Calibre’s `ebook-convert` ([`pdfdol.tools.ebook_convert_to_pdf()`](pdfdol.tools.html.md#pdfdol.tools.ebook_convert_to_pdf)).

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
  [`EpubLayout`](#pdfdol.epub.EpubLayout)
