"""Utils for pdfdol"""

from pypdf import PdfReader, PdfWriter, PageObject
from pypdf.generic import ArrayObject, ContentStream, DictionaryObject
from typing import Union
from collections.abc import Iterable, Mapping, Callable, Iterable
import io
import os
from pathlib import Path
from contextlib import redirect_stderr, nullcontext, suppress

from dol import Pipe, filt_iter, wrap_kvs, Files

PDF_AND_IMAGE_SUFFIXES = (".pdf", ".png", ".jpg", ".jpeg", ".bmp", ".gif", ".tiff")


def filter_suffixes_any_case(*suffixes: str) -> Callable:
    """Make a function that keeps the keys of a mapping that end with one of ``suffixes``,
    in any case.

    >>> is_pdf = filter_suffixes_any_case(".pdf")
    >>> list(is_pdf({"a.pdf": 1, "Z.PDF": 2, "notes.txt": 3}))
    ['a.pdf', 'Z.PDF']

    A key that names no file (a number, say) is a ``TypeError``: nothing is left out
    without a word.
    """
    suffixes = tuple(suffix.lower() for suffix in suffixes)
    return filt_iter(filt=lambda key: os.fspath(key).lower().endswith(suffixes))


filter_pdfs = filter_suffixes_any_case(".pdf")
filter_pdfs_and_images = filter_suffixes_any_case(*PDF_AND_IMAGE_SUFFIXES)

PdfPages = Iterable[PageObject]
Filepath = str
PdfPagesSpec = Union[PdfPages, Filepath]


# TODO: generalize functions so they can work with pdf objects, not just filepaths
def add_affix(string: str, *, prefix: str = None, suffix: str = None):
    """Add a suffix and/or prefix to a filepath.

    >>> add_affix('file.pdf', prefix='new_', suffix='_for_you')
    'new_file_for_you.pdf'
    """
    if suffix:
        string = string.rsplit(".", 1)
        string = f"{string[0]}{suffix}.{string[1]}"
    if prefix:
        string = f"{prefix}{string}"
    return string


def affix_source_if_target_not_given(
    src: str, target: str = None, *, prefix: str = None, suffix: str = None
):
    """
    If target is None, affix the source filepath and return it.

    >>> affix_source_if_target_not_given(
    ...     'file.pdf', 'target_exists', prefix='new_', suffix='_for_you'
    ... )
    'target_exists'
    >>> affix_source_if_target_not_given(
    ...     'file.pdf', None, prefix='new_', suffix='_for_you'
    ... )
    'new_file_for_you.pdf'

    """
    if target is None:
        return add_affix(src, prefix=prefix, suffix=suffix)
    return target


def ensure_pages(pages: PdfPagesSpec) -> PdfPages:
    """Ensure that pages are given as a sequence of PageObject objects."""
    if isinstance(pages, str):
        filepath = pages
        return PdfReader(filepath).pages
    return pages


# Operators of a page's content stream (PDF 32000-1, tables 51 and 74)
_FILL_OPERATORS = {b"f", b"F", b"f*"}
_STROKE_OPERATORS = {b"S", b"s"}
_FILL_AND_STROKE_OPERATORS = {b"B", b"B*", b"b", b"b*"}
_IMAGE_OR_SHADING_OPERATORS = {b"INLINE IMAGE", b"sh"}
# operator -> (what it colours, the colour space it implies; None: the current one)
_COLOUR_OPERATORS = {
    b"g": ("fill", "/DeviceGray"),
    b"rg": ("fill", "/DeviceRGB"),
    b"k": ("fill", "/DeviceCMYK"),
    b"sc": ("fill", None),
    b"scn": ("fill", None),
    b"G": ("stroke", "/DeviceGray"),
    b"RG": ("stroke", "/DeviceRGB"),
    b"K": ("stroke", "/DeviceCMYK"),
    b"SC": ("stroke", None),
    b"SCN": ("stroke", None),
}
_COLOUR_SPACE_OPERATORS = {b"cs": "fill", b"CS": "stroke"}
_WHITE = {
    "/DeviceGray": (1,),
    "/CalGray": (1,),
    "/DeviceRGB": (1, 1, 1),
    "/CalRGB": (1, 1, 1),
    "/DeviceCMYK": (0, 0, 0, 0),
}
_ICC_SPACES = {1: "/DeviceGray", 3: "/DeviceRGB", 4: "/DeviceCMYK"}
_ANNOTATIONS_WITHOUT_CONTENT = {"/Link", "/Popup"}


def _entry(resources, category, name):
    """The object that ``resources`` calls ``name``, or None."""
    entries = resources.get(category)
    entry = entries.get_object().get(name) if entries is not None else None
    return entry.get_object() if entry is not None else None


def _colour_space_name(name, resources):
    """The family of a colour space; an ICC profile counts as the space it stands for."""
    space = _entry(resources, "/ColorSpace", name)
    if space is None:
        return name
    if not isinstance(space, list):
        return space
    if space[0] == "/ICCBased":
        profile = space[1].get_object()
        if any(bound not in (0, 1) for bound in profile.get("/Range", ())):  # Lab, say
            return None
        return _ICC_SPACES.get(profile.get("/N"))
    return space[0]


def _draws_something(content, resources, pdf, *, white=None, visited=None) -> bool:
    """Whether a content stream paints an image, a shading, a line or a shape.

    Painting in white does not count: many programs paint a white background first.
    A colour or an object that cannot be told is taken as visible.

    ``white`` says whether the fill and the stroke colours are white at the start.
    ``visited`` holds the forms already looked at, so that each is read once for the same
    resources and colours, however often the page paints it.
    """
    state = dict(white or {"fill": False, "stroke": False})
    visited = {} if visited is None else visited
    spaces = {}
    saved = []
    for operands, operator in content.operations:
        if operator == b"q":
            saved.append((dict(state), dict(spaces)))
        elif operator == b"Q":  # without its "q", the colours cannot be told
            state, spaces = saved.pop() if saved else (dict.fromkeys(state, False), {})
        elif operator in _COLOUR_SPACE_OPERATORS:
            what = _COLOUR_SPACE_OPERATORS[operator]
            spaces[what] = _colour_space_name(operands[0], resources)
            state[what] = False
        elif operator in _COLOUR_OPERATORS:
            what, space = _COLOUR_OPERATORS[operator]
            spaces[what] = space or spaces.get(what)
            state[what] = tuple(operands) == _WHITE.get(spaces[what])
        elif operator in _IMAGE_OR_SHADING_OPERATORS:
            return True
        elif operator in _FILL_OPERATORS and not state["fill"]:
            return True
        elif operator in _STROKE_OPERATORS and not state["stroke"]:
            return True
        elif operator in _FILL_AND_STROKE_OPERATORS and not all(state.values()):
            return True
        elif operator == b"Do":
            xobject = _entry(resources, "/XObject", operands[0])
            if xobject is None or xobject.get("/Subtype") != "/Form":
                return True
            own_resources = xobject.get("/Resources", resources).get_object()
            visit = (id(xobject), id(own_resources), *state.values())
            if visit in visited:
                continue
            visited[visit] = xobject, own_resources  # kept alive, so the ids stay theirs
            form = ContentStream(xobject, pdf)
            if _draws_something(
                form, own_resources, pdf, white=state, visited=visited
            ):
                return True
    return False


def has_graphics(page: PageObject) -> bool:
    """Whether a page shows something else than text: an image, a drawing, or an
    annotation other than a link (a signature, a stamp, handwriting).

    A page too damaged to tell counts as one that does.
    """
    try:
        annotations = page.get("/Annots", ArrayObject()).get_object()
        for annotation in annotations if isinstance(annotations, list) else ():
            annotation = annotation.get_object()
            if not isinstance(annotation, dict):  # null, or missing from the file
                continue
            if annotation.get("/Subtype") not in _ANNOTATIONS_WITHOUT_CONTENT:
                return True
        content = page.get_contents()
        if content is None:
            return False
        resources = page.get("/Resources", DictionaryObject()).get_object()
        return _draws_something(content, resources, page.pdf)
    except Exception:  # damaged files fail in many ways, and losing a page is worse
        return True


def is_page_empty(
    page: PageObject, min_n_characters: int = 1, *, text_only: bool = False
) -> bool:
    """Whether a PDF page has fewer than ``min_n_characters`` characters of text, and
    no image or drawing either.

    A scanned page has no text that can be read, but it is not empty. The scan of a blank
    sheet is an image like any other, so it is not empty either. Text that is there but
    reads as nothing but spaces does not count. With ``text_only=True``
    images and drawings are not looked at.
    """
    if len(page.extract_text().strip()) >= min_n_characters:
        return False
    return text_only or not has_graphics(page)


def remove_empty_pages(
    pages: PdfPagesSpec,
    output_path: str = None,
    *,
    page_is_empty: Callable = None,
    suppress_warnings: bool = True,
):
    """Remove empty pages from a PDF file: those with no text, image or drawing.

    ``page_is_empty`` decides which pages go; the default is :func:`is_page_empty`. To
    remove every page without text, pictures included, pass
    ``functools.partial(is_page_empty, text_only=True)``.
    """

    if isinstance(pages, str) and output_path is None:
        filepath = pages
        output_path = affix_source_if_target_not_given(
            filepath, output_path, suffix="_without_empty_pages"
        )
    assert isinstance(
        output_path, str
    ), f"output_path must be a string, not {output_path}"

    pages = ensure_pages(pages)

    if page_is_empty is None:
        page_is_empty = is_page_empty

    writer = PdfWriter()

    context_manager = (
        nullcontext()
        if not suppress_warnings
        else redirect_stderr(open(os.devnull, "w"))
    )

    with context_manager:
        for i, page in enumerate(pages):
            if not page_is_empty(page):
                writer.add_page(page)

    with open(output_path, "wb") as out_pdf:
        writer.write(out_pdf)

    return output_path
