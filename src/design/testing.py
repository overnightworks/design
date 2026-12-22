"""The render pass of docs/languages.md for a Python Playwright test.

It runs the one script `render-pass.js` that `overnightworks-design/testing` runs, and raises the same text.
A page or frame of Playwright's sync API fits `RenderPassPage`; the async API does not, and a type checker says so.
"""

import inspect
import json
import re
from collections.abc import Mapping
from importlib.resources import files
from typing import TYPE_CHECKING, Final, Protocol, TypedDict, cast

from design.words import WORDS

if TYPE_CHECKING:
    from collections.abc import Iterable

__all__ = ["STANDARD_SIZES", "RenderPassPage", "Size", "assert_render_pass"]


class Size(TypedDict):
    """A browser window size in CSS pixels, as Playwright's `set_viewport_size` takes it."""

    width: int
    height: int


STANDARD_SIZES: Final[tuple[Size, Size]] = ({"width": 390, "height": 844}, {"width": 1280, "height": 800})
"""The two sizes of "The render pass"; an app may check more."""


class RenderPassPage(Protocol):
    """What the check asks of a page or frame."""

    def evaluate(self, expression: str, /) -> list[str]:
        """Evaluates the JavaScript expression in the page, waits for its promise and returns its value."""
        ...


# The script is one exported function beside its helpers, so the page runs it as the body of one expression,
# without a module loader.
_EXPORT: Final = re.compile(r"^export default ", re.MULTILINE)


def _expression(script: str, options: Mapping[str, object]) -> str:
    """The expression that runs the whole script in the page and calls its function once with the options."""
    return f"(async () => {{\n{_EXPORT.sub('', script)}\nreturn renderPass({json.dumps(options)});\n}})()"


def _listed(values: Iterable[str], argument: str) -> list[str]:
    """The strings of a list, tuple or other iterable; a bare string would split into characters."""
    if isinstance(values, str):
        message = f"{argument} is a collection of strings, not the one string {values!r}"
        raise TypeError(message)
    return [*values]


def _app_words(words: object) -> dict[object, object]:
    """The app's words as plain dicts, so every mapping serialises; any other shape than the script reads is refused."""
    if words is None:
        return {}
    if not isinstance(words, Mapping):
        message = f"words is a mapping of languages to mappings of keys, not a {type(words).__name__}"
        raise TypeError(message)
    tables = cast("Mapping[object, object]", words)
    return {language: _language_words(language, table) for language, table in tables.items()}


def _language_words(language: object, table: object) -> dict[object, object]:
    if not isinstance(table, Mapping):
        message = f"words[{language!r}] is a mapping of keys, not a {type(table).__name__}"
        raise TypeError(message)
    entries = cast("Mapping[object, object]", table)
    return {key: _word(language, key, entry) for key, entry in entries.items()}


def _word(language: object, key: object, entry: object) -> str | dict[object, object]:
    if isinstance(entry, str):
        return entry
    if isinstance(entry, Mapping):
        plurals = dict(cast("Mapping[object, object]", entry))
        if all(isinstance(text, str) for text in plurals.values()):
            return plurals
    message = f"words[{language!r}][{key!r}] is a string or a mapping of plural categories to strings, not {entry!r}"
    raise TypeError(message)


def assert_render_pass[L: str, K: str, C: str](
    page: RenderPassPage,
    *,
    language: str,
    keys: Iterable[str] = (),
    words: Mapping[L, Mapping[K, str | Mapping[C, str]]] | None = None,
    root: str | None = None,
    allow_overflow: Iterable[str] = (),
    allow_overflow_with_content: Iterable[str] = (),
    user_content: Iterable[str] = (),
) -> None:
    """Runs the render pass on a page the test has awaited its own ready sign on.

    `keys` are the app's own catalog keys; the kit's are always checked. `words` is the app's generated `WORDS`, whole;
    the kit's are always compared, and a language the kit does not offer raises a usage error. `root` selects the one
    region to check, and a selector that matches no element, several, or one element that is itself hidden raises a
    usage error. `allow_overflow` selects the boxes that may reach past their surroundings: no element around one is
    reported for it, while the box and each element inside it are still measured against their own width.
    `allow_overflow_with_content` selects the regions that may overflow with everything inside them, which a box
    whose own decoration reaches past it needs; an element in both is excused whole. `user_content` selects the
    regions whose text is not compared with the words. A bare string for `keys`, `allow_overflow`,
    `allow_overflow_with_content` or `user_content` raises a `TypeError`, as do `words` of any other shape than
    languages to keys to a string or plural strings, and a page of Playwright's async API. A selector the browser
    cannot parse, in any option that takes one, raises a usage error.
    Raises one `AssertionError` that lists every finding with its place.
    """
    script = files("design").joinpath("render-pass.js").read_text(encoding="utf-8")
    options = {
        "language": language,
        "keys": _listed(keys, "keys"),
        "kitWords": WORDS,
        "words": _app_words(words),
        "root": root,
        "allowOverflow": _listed(allow_overflow, "allow_overflow"),
        "allowOverflowWithContent": _listed(allow_overflow_with_content, "allow_overflow_with_content"),
        "userContent": _listed(user_content, "user_content"),
    }
    findings = page.evaluate(_expression(script, options))
    if inspect.iscoroutine(findings):
        findings.close()
        message = "assert_render_pass runs on a page of Playwright's sync API; an async page cannot be awaited here"
        raise TypeError(message)
    if findings:
        detail = "\n- ".join(findings)
        message = f"Render pass findings ({language}):\n- {detail}"
        raise AssertionError(message)
