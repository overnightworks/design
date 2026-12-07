from typing import TYPE_CHECKING, cast

import pytest

import design.testing

if TYPE_CHECKING:
    from collections.abc import Callable

SYNC_PAGE_AND_FRAME = """
from playwright.sync_api import Frame, Page

from design.testing import STANDARD_SIZES, assert_render_pass


def on_page(page: Page) -> None:
    page.set_viewport_size(STANDARD_SIZES[0])
    assert_render_pass(page, language="de", keys=["board.title"], root="#view", allow_overflow=[".table"])


def on_frame(frame: Frame) -> None:
    assert_render_pass(frame, language="de")
"""
ASYNC_PAGE = """
from playwright.async_api import Page

from design.testing import assert_render_pass


def on_page(page: Page) -> None:
    assert_render_pass(page, language="de")
"""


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


@pytest.mark.parametrize("argument", ["keys", "allow_overflow"])
def test_a_bare_string_for_a_collection_of_strings_is_refused_instead_of_split_into_characters(argument: str) -> None:
    page = cast("design.testing.RenderPassPage", None)

    with pytest.raises(TypeError, match=argument):
        design.testing.assert_render_pass(page, language="de", **{argument: "board.title"})


def test_the_public_surface_is_the_render_pass_helper_and_its_sizes() -> None:
    """LANG-8."""
    assert sorted(design.testing.__all__) == ["RenderPassPage", "STANDARD_SIZES", "Size", "assert_render_pass"]
