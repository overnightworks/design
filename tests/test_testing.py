from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from types import MappingProxyType
from typing import TYPE_CHECKING, Literal, overload

import pytest

from design.testing import (
    RENDER_PASS_VIEWPORTS,
    ConsoleMessageLike,
    assert_render_pass,
    further_languages,
    render_pass_script,
    watch_page_errors,
)

if TYPE_CHECKING:
    from collections.abc import Callable


@dataclass(frozen=True)
class FakeConsoleMessage:
    type: str
    text: str


class FakePage:
    def __init__(self, evaluate_result: object = None) -> None:
        self.evaluate_result: object = [] if evaluate_result is None else evaluate_result
        self.calls: list[tuple[str, object]] = []
        self._listeners: dict[str, list[Callable[..., None]]] = {"console": [], "pageerror": []}

    def evaluate(self, expression: str, arg: object = None) -> object:
        self.calls.append((expression, arg))
        return self.evaluate_result

    @overload
    def on(self, event: Literal["console"], f: Callable[[ConsoleMessageLike], None]) -> None: ...

    @overload
    def on(self, event: Literal["pageerror"], f: Callable[[BaseException], None]) -> None: ...

    def on(self, event: str, f: Callable[..., None]) -> None:
        self._listeners[event].append(f)

    def emit_console(self, kind: str, text: str) -> None:
        message = FakeConsoleMessage(type=kind, text=text)
        for listener in self._listeners["console"]:
            listener(message)

    def emit_pageerror(self, error: BaseException) -> None:
        for listener in self._listeners["pageerror"]:
            listener(error)


def test_render_pass_viewports_are_canonical_and_immutable() -> None:
    assert isinstance(RENDER_PASS_VIEWPORTS, MappingProxyType)
    assert dict(RENDER_PASS_VIEWPORTS) == {
        "mobile": {"width": 390, "height": 844},
        "desktop": {"width": 1280, "height": 800},
    }


@pytest.mark.parametrize(
    ("offered", "source", "expected"),
    [
        pytest.param(("de", "en", "fr"), "de", ("en", "fr"), id="multiple languages"),
        pytest.param(("en",), "en", (), id="source only"),
    ],
)
def test_further_languages_returns_all_offered_languages_beyond_source(
    offered: tuple[str, ...], source: str, expected: tuple[str, ...]
) -> None:
    assert further_languages(offered, source) == expected


def test_render_pass_script_parses_and_runs_as_a_valid_js_function() -> None:
    script = render_pass_script()
    probe = (
        "const fn = eval(process.argv[1]);"
        "globalThis.document = {"
        "  documentElement: {"
        "    getAttribute: (name) => (name === 'lang' ? 'en' : null),"
        "    clientWidth: 390, scrollWidth: 390, closest: () => null"
        "  },"
        "  body: {"
        "    querySelectorAll: () => [], getClientRects: () => [],"
        "    childNodes: [], getAttribute: () => null, localName: 'body', classList: []"
        "  }"
        "};"
        "globalThis.getComputedStyle = () => ({ visibility: 'visible', overflowX: 'visible', textOverflow: 'clip' });"
        "process.stdout.write(JSON.stringify(fn({ language: 'en', catalogKeys: ['a.b'] })));"
    )
    result = subprocess.run(
        ["node", "--input-type=module", "--eval", probe, script],
        check=True,
        capture_output=True,
        text=True,
    )
    assert json.loads(result.stdout) == []


def test_assert_render_pass_passes_on_empty_findings_and_forwards_options() -> None:
    page = FakePage(evaluate_result=[])

    assert_render_pass(
        page,
        language="en",
        catalog_keys=("signIn.logIn", "account.logOut"),
        allow_overflow_selectors=(".wide",),
    )

    assert len(page.calls) == 1
    expression, arg = page.calls[0]
    assert expression == render_pass_script()
    assert arg == {
        "language": "en",
        "catalogKeys": ["signIn.logIn", "account.logOut"],
        "allowOverflowSelectors": [".wide"],
    }


def test_assert_render_pass_raises_assertion_error_with_dom_findings() -> None:
    page = FakePage(evaluate_result=['lang: expected "en", got "de"', "catalog key: signIn.logIn in p"])

    with pytest.raises(AssertionError, match=r"Render pass failed \(en\):[\s\S]*catalog key: signIn\.logIn"):
        assert_render_pass(page, language="en", catalog_keys=("signIn.logIn",))


def test_assert_render_pass_raises_type_error_on_non_list_evaluator_result() -> None:
    page = FakePage(evaluate_result="not-a-list")

    with pytest.raises(TypeError, match="expected list"):
        assert_render_pass(page, language="en", catalog_keys=())


def test_watch_page_errors_filters_allowed_statuses_and_clears_between_assertions() -> None:
    page = FakePage(evaluate_result=[])
    watch_page_errors(page)
    watch_page_errors(page)

    page.emit_console("warning", "ignored warning")
    page.emit_console("error", "Failed to load resource: the server responded with a status of 403 (Forbidden)")
    assert_render_pass(page, language="en", catalog_keys=(), allow_console_statuses=(403,))

    page.emit_console("error", "Failed to load resource: the server responded with a status of 500 (Server Error)")
    page.emit_console("error", "Unexpected console failure")
    page.emit_pageerror(RuntimeError("Uncaught boom"))
    with pytest.raises(
        AssertionError,
        match=r"console: .*status of 500[\s\S]*console: Unexpected console failure[\s\S]*pageerror: Uncaught boom",
    ):
        assert_render_pass(page, language="en", catalog_keys=(), allow_console_statuses=(403,))

    assert_render_pass(page, language="en", catalog_keys=())
