import json
import re
from typing import TYPE_CHECKING, Any, cast

import pytest

import design.testing
from design.words import WORDS

if TYPE_CHECKING:
    from collections.abc import Callable

SYNC_PAGE_AND_FRAME = """
from playwright.sync_api import Frame, Page

from design.testing import STANDARD_SIZES, assert_render_pass
from design.words import WORDS


def on_page(page: Page) -> None:
    page.set_viewport_size(STANDARD_SIZES[0])
    assert_render_pass(
        page,
        language="de",
        keys=["board.title"],
        root="#view",
        allow_overflow=[".table"],
        user_content=[".song"],
        words={"de": {"app.greeting": "Hallo {name}", "app.songs": {"one": "Ein Lied", "other": "{count} Lieder"}}},
    )
    assert_render_pass(page, language="de", words=WORDS)


def on_frame(frame: Frame) -> None:
    assert_render_pass(frame, language="de")
"""
ASYNC_PAGE = """
from playwright.async_api import Page

from design.testing import assert_render_pass


def on_page(page: Page) -> None:
    assert_render_pass(page, language="de")
"""


class RecordingPage:
    """A page that answers with no finding and keeps the options the expression hands to the script."""

    def __init__(self) -> None:
        self.options: dict[str, object] = {}

    def evaluate(self, expression: str, /) -> list[str]:
        (options,) = re.findall(r"\nreturn renderPass\((.*)\);\n\}\)\(\)$", expression, re.DOTALL)
        self.options = json.loads(options)
        return []


def test_a_consumers_pyright_strict_accepts_a_sync_page_and_frame(diagnostics: Callable[..., list[str]]) -> None:
    assert diagnostics(consumer=SYNC_PAGE_AND_FRAME) == []


def test_a_consumers_pyright_strict_rejects_an_async_page_which_the_check_does_not_support_yet(
    diagnostics: Callable[..., list[str]],
) -> None:
    (finding,) = diagnostics(consumer=ASYNC_PAGE)

    assert finding.startswith("reportArgumentType")


def test_an_async_page_that_no_type_checker_stopped_is_refused_naming_the_async_api() -> None:
    class AsyncPage:
        async def evaluate(self, expression: str, /) -> list[str]:
            return []

    page = cast("design.testing.RenderPassPage", AsyncPage())

    with pytest.raises(TypeError, match="async"):
        design.testing.assert_render_pass(page, language="de")


def test_the_kits_words_and_the_apps_own_go_whole_and_apart_to_the_script_with_the_user_content_regions() -> None:
    page = RecordingPage()
    own = {"en": {"app.greeting": "Hello {name}", "app.songs": {"one": "One song", "other": "{count} songs"}}}

    design.testing.assert_render_pass(page, language="de", keys=["board.title"], words=own, user_content=[".song"])

    assert page.options == {
        "language": "de",
        "keys": ["board.title"],
        "kitWords": WORDS,
        "words": own,
        "root": None,
        "allowOverflow": [],
        "userContent": [".song"],
    }


def test_without_words_of_its_own_the_script_gets_none() -> None:
    page = RecordingPage()

    design.testing.assert_render_pass(page, language="de")

    assert page.options["words"] == {}


@pytest.mark.parametrize("argument", ["keys", "allow_overflow", "user_content"])
def test_a_bare_string_for_a_collection_of_strings_is_refused_instead_of_split_into_characters(argument: str) -> None:
    page = cast("design.testing.RenderPassPage", None)

    with pytest.raises(TypeError, match=argument):
        design.testing.assert_render_pass(page, language="de", **cast("dict[str, Any]", {argument: "board.title"}))


def test_the_public_surface_is_the_render_pass_helper_and_its_sizes() -> None:
    """LANG-8."""
    assert sorted(design.testing.__all__) == ["RenderPassPage", "STANDARD_SIZES", "Size", "assert_render_pass"]
