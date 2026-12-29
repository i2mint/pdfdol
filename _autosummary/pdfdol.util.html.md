# pdfdol.util

Utils for pdfdol

### Functions

| [`add_affix`](#pdfdol.util.add_affix)(string, \*[, prefix, suffix])       | Add a suffix and/or prefix to a filepath.                                                                                                   |
|------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------|
| [`affix_source_if_target_not_given`](#pdfdol.util.affix_source_if_target_not_given)(src[, ...])  | If target is None, affix the source filepath and return it.                                                                                 |
| [`ensure_pages`](#pdfdol.util.ensure_pages)(pages)                           | Ensure that pages are given as a sequence of PageObject objects.                                                                            |
| [`filter_suffixes_any_case`](#pdfdol.util.filter_suffixes_any_case)(\*suffixes)          | Make a function that keeps the keys of a mapping that end with one of `suffixes`, in any case.                                              |
| [`has_graphics`](#pdfdol.util.has_graphics)(page)                            | Whether a page shows something else than text: an image, a drawing, or an annotation other than a link (a signature, a stamp, handwriting). |
| [`is_page_empty`](#pdfdol.util.is_page_empty)(page[, min_n_characters, ...])  | Whether a PDF page has fewer than `min_n_characters` characters of text, and no image or drawing either.                                    |
| [`remove_empty_pages`](#pdfdol.util.remove_empty_pages)(pages[, output_path, ...]) | Remove empty pages from a PDF file: those with no text, image or drawing.                                                                   |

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

`page_is_empty` decides which pages go; the default is [`is_page_empty()`](#pdfdol.util.is_page_empty). To
remove every page without text, pictures included, pass
`functools.partial(is_page_empty, text_only=True)`.
