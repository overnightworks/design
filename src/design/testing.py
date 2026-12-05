"""Shared Playwright render-pass and language helpers backed by `design/render-pass.js`."""

from __future__ import annotations

import re
from dataclasses import dataclass
from importlib.resources import files
from types import MappingProxyType
from typing import TYPE_CHECKING, Final, Literal, Protocol, TypedDict, TypeIs, overload
from weakref import WeakKeyDictionary

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Mapping, Sequence


class Viewport(TypedDict):
    """Browser viewport dimensions in CSS pixels."""

    width: int
    height: int


RENDER_PASS_VIEWPORTS: Final[Mapping[str, Viewport]] = MappingProxyType(
    {
        "mobile": {"width": 390, "height": 844},
        "desktop": {"width": 1280, "height": 800},
    }
)


class ConsoleMessageLike(Protocol):
    """Minimal Playwright `ConsoleMessage` contract used by page-error tracking."""

    @property
    def type(self) -> str: ...

    @property
    def text(self) -> str: ...


class RenderPassPage(Protocol):
    """Minimal Playwright `Page` contract used by `watch_page_errors` and `assert_render_pass`."""

    def evaluate(self, expression: str, arg: object = None) -> object: ...

    @overload
    def on(self, event: Literal["console"], f: Callable[[ConsoleMessageLike], None]) -> None: ...

    @overload
    def on(self, event: Literal["pageerror"], f: Callable[[BaseException], None]) -> None: ...


@dataclass(frozen=True)
class _PageErrorRecord:
    kind: Literal["console", "pageerror"]
    message: str


_CONSOLE_STATUS = re.compile(r"\bstatus of (\d{3})\b")
_RENDER_PASS_MARKER = "export function evaluateRenderPass"
_RECORDED_ERRORS: WeakKeyDictionary[RenderPassPage, list[_PageErrorRecord]] = WeakKeyDictionary()


def further_languages[Language: str](languages: Sequence[Language], source: Language) -> tuple[Language, ...]:
    """Return every offered language beyond `source`, preserving the offered order."""
    return tuple(language for language in languages if language != source)


def render_pass_script() -> str:
    """Return the shared browser-side render-pass evaluator function expression."""
    source = files("design").joinpath("render-pass.js").read_text(encoding="utf-8")
    start = source.index(_RENDER_PASS_MARKER)
    return f"({source[start:].removeprefix('export ').strip()})"


def watch_page_errors(page: RenderPassPage) -> None:
    """Record console errors and uncaught page errors on `page` for `assert_render_pass`."""
    if page in _RECORDED_ERRORS:
        return
    entries: list[_PageErrorRecord] = []
    _RECORDED_ERRORS[page] = entries

    def on_console(message: ConsoleMessageLike) -> None:
        if message.type == "error":
            entries.append(_PageErrorRecord(kind="console", message=message.text))

    def on_pageerror(error: BaseException) -> None:
        entries.append(_PageErrorRecord(kind="pageerror", message=str(error)))

    page.on("console", on_console)
    page.on("pageerror", on_pageerror)


def _is_object_list(value: object) -> TypeIs[list[object]]:
    return isinstance(value, list)


def _is_allowed_console_error(message: str, allowed_statuses: Collection[int]) -> bool:
    match = _CONSOLE_STATUS.search(message)
    return match is not None and int(match.group(1)) in allowed_statuses


def assert_render_pass(
    page: RenderPassPage,
    *,
    language: str,
    catalog_keys: Sequence[str],
    allow_console_statuses: Collection[int] = (),
    allow_overflow_selectors: Sequence[str] = (),
) -> None:
    """Assert `<html lang>`, no leaked keys/objects/functions, no horizontal overflow, and no unexpected errors."""
    raw_findings = page.evaluate(
        render_pass_script(),
        {
            "language": language,
            "catalogKeys": list(catalog_keys),
            "allowOverflowSelectors": list(allow_overflow_selectors),
        },
    )
    if not _is_object_list(raw_findings):
        msg = f"Render pass evaluator returned {type(raw_findings).__name__}, expected list"
        raise TypeError(msg)
    findings = [str(item) for item in raw_findings]

    recorded = _RECORDED_ERRORS.get(page)
    if recorded is not None:
        for entry in recorded:
            if entry.kind == "console" and _is_allowed_console_error(entry.message, allow_console_statuses):
                continue
            findings.append(f"{entry.kind}: {entry.message}")
        recorded.clear()

    if findings:
        detail = "\n- ".join(findings)
        msg = f"Render pass failed ({language}):\n- {detail}"
        raise AssertionError(msg)
