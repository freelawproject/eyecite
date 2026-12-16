import re
from collections.abc import Callable, Iterable

import lxml.html


def clean_text(text, steps: Iterable[str | Callable[[str], str]]) -> str:
    """Given a list of "cleaning" functions, apply each in sequence to a
    given text string and return the result. Steps may be the names of
    functions in `eyecite.clean`, or other custom callables. You may wish to
    use this tool to pre-process your text before feeding it into
    `eyecite.find.get_citations`, especially if the text was
    OCR'd from a PDF.

    Args:
        text: The text to clean.
        steps: Any `Iterable` (e.g., a list) of cleaning functions to apply.

    Returns:
        The cleaned text.
    """
    for step in steps:
        if step in cleaners_lookup:
            step_func = cleaners_lookup[step]  # type: ignore
        elif callable(step):
            step_func = step
        else:
            raise ValueError(
                "clean_text steps must be callable "
                f"or one of {list(cleaners_lookup.keys())}"
            )
        text = step_func(text)

    return text  # type: ignore


_IGNORED_TAGS = frozenset(
    {
        "head",
        "link",
        "page-number",
        "script",
        "style",
    }
)
_BLOCK_TAGS = frozenset(
    {
        "address",
        "article",
        "aside",
        "blockquote",
        "br",
        "caption",
        "dd",
        "div",
        "dl",
        "dt",
        "fieldset",
        "figcaption",
        "figure",
        "footer",
        "form",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "header",
        "hr",
        "li",
        "main",
        "nav",
        "ol",
        "p",
        "pre",
        "section",
        "table",
        "tbody",
        "td",
        "tfoot",
        "th",
        "thead",
        "tr",
        "ul",
    }
)
_SEPARATED_TAGS = frozenset({"footnotemark", "sup"})
_SEPARATED_CLASSES = frozenset({"footnotemark", "page-label"})


def html(html_content: str) -> str:
    """Given HTML markup, return only text that would be rendered visibly.
    Adopted from freelawproject/juriscraper/lib/html_utils.py#L163.

    Does not add a space right after a closing inline tag (such as
    ``<a>410 U.S. 113</a>, 115`` or ``<em>Id</em>.``) or a removed page
    marker (``can<page-number>*642</page-number>not``). Adds spaces at block
    tags, around footnote and page-label tags, when a non-empty tag opens,
    and where whitespace already sits between nodes.

    Args:
        html_content: The HTML string.

    Returns:
        Text that is visible.
    """
    html_tree = lxml.html.fromstring(html_content)
    parts: list[str] = []
    need_space = False

    def _append_text(text: str) -> None:
        nonlocal need_space
        if not text:
            return
        if text.isspace():
            if parts:
                need_space = True
            return
        if (
            need_space
            and parts
            and not parts[-1][-1].isspace()
            and not text[0].isspace()
        ):
            parts.append(" ")
        need_space = False
        parts.append(text)

    def _walk(elem: lxml.html.HtmlElement) -> None:
        nonlocal need_space
        if not isinstance(elem.tag, str):
            return
        tag = elem.tag.lower()
        classes = set((elem.get("class") or "").split())
        if tag in _IGNORED_TAGS or "star-pagination" in classes:
            return

        is_boundary = (
            tag in _BLOCK_TAGS
            or tag in _SEPARATED_TAGS
            or bool(classes & _SEPARATED_CLASSES)
        )
        prev_need_space = need_space
        parts_before = len(parts)
        if parts:
            need_space = True

        if elem.text:
            _append_text(elem.text)

        for child in elem:
            _walk(child)
            if child.tail:
                _append_text(child.tail)

        if is_boundary:
            if parts:
                need_space = True
        elif len(parts) == parts_before:
            # Empty inline tag (like an empty anchor); do not add a space.
            need_space = prev_need_space

    _walk(html_tree)
    return "".join(parts)


def inline_whitespace(text: str) -> str:
    """Collapse multiple spaces or tabs within a string into one space
    character.

    Args:
        text: The input string.

    Returns:
        Text with collapsed spaces and tabs.
    """
    return re.sub(r"[ \t]+", " ", text)


def all_whitespace(text: str) -> str:
    """Collapse multiple whitespace characters within a string into one space
    character.

    Args:
        text: The input string.

    Returns:
        Text with collapsed whitespace characters.
    """
    return re.sub(r"[\u200b\s]+", " ", text)


def underscores(text: str) -> str:
    """Remove strings of two or more underscores that are common
    in text extracted from PDFs.

    Args:
        text: The input string.

    Returns:
        Text without underscores.
    """
    return re.sub(r"__+", "", text)


def xml(text: str) -> str:
    """Remove the XML opening tag.

    Needed when the same document is to be cleaned using `html`, since the
    presence of such tags would break the use of `lxml.html.fromstring`.

    Args:
        text: The input string.

    Returns:
        Text without xml opening tag.
    """
    return re.sub(r"^<\?xml.*?\?>", "", text, count=1)


cleaners_lookup: dict[str, Callable[[str], str]] = {
    "html": html,
    "inline_whitespace": inline_whitespace,
    "all_whitespace": all_whitespace,
    "underscores": underscores,
    "xml": xml,
}
