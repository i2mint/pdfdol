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

| [`base`](pdfdol.base.html.md#module-pdfdol.base)         | Base objects for pdfdol                                                                 |
|----------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------|
| [`bundle`](pdfdol.bundle.html.md#module-pdfdol.bundle)     | Bundle several PDFs into one, with a contents page, per-document headers and bookmarks. |
| [`checks`](pdfdol.checks.html.md#module-pdfdol.checks)     | Checks that verify a PDF, rather than looking at a few of its pages.                    |
| [`chromium`](pdfdol.chromium.html.md#module-pdfdol.chromium) | Headless Chromium engine: print web pages designed for the screen.                      |
| [`download`](pdfdol.download.html.md#module-pdfdol.download) | Download PDF articles from markdown-formatted text.                                     |
| [`epub`](pdfdol.epub.html.md#module-pdfdol.epub)         | Epub to PDF without Calibre, for epubs that are pages of images.                        |
| [`figures`](pdfdol.figures.html.md#module-pdfdol.figures)   | Crop a figure or table out of a PDF by its caption, and locate a quoted passage.        |
| [`tools`](pdfdol.tools.html.md#module-pdfdol.tools)       | Pdf Tools.                                                                              |
| [`util`](pdfdol.util.html.md#module-pdfdol.util)         | Utils for pdfdol                                                                        |
