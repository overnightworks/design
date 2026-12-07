"""The render pass of docs/languages.md for a Python Playwright test.

It runs the one script `render-pass.js` that `overnightworks-design/testing` runs, and raises the same text.
A page or frame of Playwright's sync API fits `RenderPassPage`; the async API does not, and a type checker says so.
"""

import inspect
import json
import re
from importlib.resources import files
from typing import TYPE_CHECKING, Final, Protocol, TypedDict

from design.words import LANGUAGES, SOURCE_LANGUAGE, WORDS

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from design.words import Category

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


def _texts(words: Iterable[str | Mapping[Category, str]]) -> list[str]:
    """The texts of the words, a plural family as its sentences; a gap reads `{name}`."""
    return [text for word in words for text in ([word] if isinstance(word, str) else word.values())]


def _words_of_languages(own: Mapping[str, Iterable[str | Mapping[Category, str]]]) -> dict[str, list[str]]:
    """The kit's words and the app's own, as the texts of each language the kit offers."""
    unknown = next((name for name in own if name not in LANGUAGES), None)
    if unknown is not None:
        offered = ", ".join(LANGUAGES)
        message = f'The render pass words name the language "{unknown}", which the kit does not offer: {offered}.'
        raise ValueError(message)
    return {language: _texts([*WORDS[language].values(), *own.get(language, ())]) for language in LANGUAGES}


def assert_render_pass(
    page: RenderPassPage,
    *,
    language: str,
    keys: Iterable[str] = (),
    words: Mapping[str, Iterable[str | Mapping[Category, str]]] | None = None,
    root: str | None = None,
    allow_overflow: Iterable[str] = (),
    user_content: Iterable[str] = (),
) -> None:
    """Runs the render pass on a page the test has awaited its own ready sign on.

    `keys` are the app's own catalog keys; the kit's are always checked. `words` are the app's own words by language,
    the values of its generated module; the kit's are always compared, and a language the kit does not offer raises a
    `ValueError`. `root` selects the one region to check, and a selector that matches no element or several raises a
    usage error. `allow_overflow` selects the regions that may overflow and `user_content` those whose text is not
    compared with the words. A bare string for `keys`, `allow_overflow` or `user_content` raises a `TypeError`, and so
    does a page of Playwright's async API. Raises one `AssertionError` that lists every finding with its place.
    """
    script = files("design").joinpath("render-pass.js").read_text(encoding="utf-8")
    options = {
        "language": language,
        "keys": [*WORDS[SOURCE_LANGUAGE], *_listed(keys, "keys")],
        "words": _words_of_languages(words or {}),
        "root": root,
        "allowOverflow": _listed(allow_overflow, "allow_overflow"),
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
