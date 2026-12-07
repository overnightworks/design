import json
import re
from typing import TYPE_CHECKING, Any, cast

import pytest

import design.testing
from design.words import LANGUAGES, WORDS

if TYPE_CHECKING:
    from collections.abc import Callable

SYNC_PAGE_AND_FRAME = """
from playwright.sync_api import Frame, Page

from design.testing import STANDARD_SIZES, assert_render_pass


def on_page(page: Page) -> None:
    page.set_viewport_size(STANDARD_SIZES[0])
    assert_render_pass(
        page,
        language="de",
        keys=["board.title"],
        root="#view",
        allow_overflow=[".table"],
        user_content=[".song"],
        words={"de": ["Hallo {name}", {"one": "Ein Lied", "other": "{count} Lieder"}]},
    )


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


def test_the_kit_words_of_every_language_the_apps_own_and_the_user_content_regions_go_to_the_script() -> None:
    page = RecordingPage()

    design.testing.assert_render_pass(
        page,
        language="de",
        user_content=[".song"],
        words={"en": ["Hello {name}", {"one": "One song", "other": "{count} songs"}]},
    )

    words = cast("dict[str, list[str]]", page.options["words"])
    assert list(words) == list(LANGUAGES)
    assert page.options["userContent"] == [".song"]
    for language in LANGUAGES:
        assert all(text in words[language] for text in WORDS[language].values() if isinstance(text, str))
    assert {"Hello {name}", "One song", "{count} songs"} <= set(words["en"])
    assert "Hello {name}" not in words["de"]


def test_words_of_a_language_the_kit_does_not_offer_are_refused_before_the_page_is_asked() -> None:
    page = RecordingPage()

    offered = ", ".join(LANGUAGES)
    with pytest.raises(ValueError, match=rf'the language "fr", which the kit does not offer: {offered}\.'):
        design.testing.assert_render_pass(page, language="de", words={"fr": ["Bonjour"]})

    assert page.options == {}


@pytest.mark.parametrize("argument", ["keys", "allow_overflow", "user_content"])
def test_a_bare_string_for_a_collection_of_strings_is_refused_instead_of_split_into_characters(argument: str) -> None:
    page = cast("design.testing.RenderPassPage", None)

    with pytest.raises(TypeError, match=argument):
        design.testing.assert_render_pass(page, language="de", **cast("dict[str, Any]", {argument: "board.title"}))


def test_the_public_surface_is_the_render_pass_helper_and_its_sizes() -> None:
    """LANG-8."""
    assert sorted(design.testing.__all__) == ["RenderPassPage", "STANDARD_SIZES", "Size", "assert_render_pass"]
