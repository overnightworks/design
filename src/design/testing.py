"""The render pass of docs/languages.md for a Python Playwright test.

It runs the one script `render-pass.js` that `overnightworks-design/testing` runs, and raises the same text.
A page or frame of Playwright's sync API fits `RenderPassPage`; the async API does not, and a type checker says so.
"""

import inspect
import json
from importlib.resources import files
from typing import TYPE_CHECKING, Final, Protocol, TypedDict

from design.words import SOURCE_LANGUAGE, WORDS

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


# The script is one exported function, so the page can run it as an expression without a module loader.
_EXPORT: Final = "export default "
_SIGNATURE: Final = "async function renderPass(options) {"


def _render_pass_function(script: str) -> str:
    """The function the script exports, as an expression."""
    body = script.strip()
    if body.startswith("/*"):
        body = body.partition("*/")[2].strip()
    function = body.removeprefix(_EXPORT)
    if function == body or not function.startswith(_SIGNATURE) or not function.endswith("}"):
        message = "render-pass.js must be one `export default async function renderPass(options)` after its comment"
        raise ValueError(message)
    return function


def _listed(values: Iterable[str], argument: str) -> list[str]:
    """The strings of a list, tuple or other iterable; a bare string would split into characters."""
    if isinstance(values, str):
        message = f"{argument} is a collection of strings, not the one string {values!r}"
        raise TypeError(message)
    return [*values]


def assert_render_pass(
    page: RenderPassPage,
    *,
    language: str,
    keys: Iterable[str] = (),
    root: str | None = None,
    allow_overflow: Iterable[str] = (),
) -> None:
    """Runs the render pass on a page the test has awaited its own ready sign on.

    `keys` are the app's own catalog keys; the kit's are always checked. `root` selects the one region to check, and a
    selector that matches no element or several raises a usage error. A bare string for `keys` or `allow_overflow`
    raises a `TypeError`, and so does a page of Playwright's async API. Raises one `AssertionError` that lists every
    finding with its place.
    """
    function = _render_pass_function(files("design").joinpath("render-pass.js").read_text(encoding="utf-8"))
    options = {
        "language": language,
        "keys": [*WORDS[SOURCE_LANGUAGE], *_listed(keys, "keys")],
        "root": root,
        "allowOverflow": _listed(allow_overflow, "allow_overflow"),
    }
    findings = page.evaluate(f"({function})({json.dumps(options)})")
    if inspect.iscoroutine(findings):
        findings.close()
        message = "assert_render_pass runs on a page of Playwright's sync API; an async page cannot be awaited here"
        raise TypeError(message)
    if findings:
        detail = "\n- ".join(findings)
        message = f"Render pass findings ({language}):\n- {detail}"
        raise AssertionError(message)
