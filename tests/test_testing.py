import json
import re
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, cast

import pytest

import design.testing
from design.words import WORDS

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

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
        allow_overflow=[".stamp"],
        allow_overflow_with_content=[".table"],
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


def test_a_consumers_pyright_strict_accepts_a_sync_page_and_frame(
    diagnostics: Callable[..., list[tuple[str, int, str]]],
) -> None:
    assert diagnostics(consumer=SYNC_PAGE_AND_FRAME) == []


def test_a_consumers_pyright_strict_rejects_an_async_page_which_the_check_does_not_support_yet(
    diagnostics: Callable[..., list[tuple[str, int, str]]],
) -> None:
    ((_, _, report),) = diagnostics(consumer=ASYNC_PAGE)

    assert report.startswith("reportArgumentType")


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
        "allowOverflowWithContent": [],
        "userContent": [".song"],
    }


@pytest.mark.parametrize("argument", ["keys", "allow_overflow", "allow_overflow_with_content", "user_content"])
def test_a_bare_string_for_a_collection_of_strings_is_refused_instead_of_split_into_characters(argument: str) -> None:
    page = cast("design.testing.RenderPassPage", None)
    collection = cast("dict[str, Any]", {argument: "board.title"})

    with pytest.raises(TypeError, match=argument):
        design.testing.assert_render_pass(page, language="de", **collection)


@pytest.mark.parametrize(
    ("words", "named"),
    [
        pytest.param([], "words is a mapping", id="an_empty_list"),
        pytest.param("de", "words is a mapping", id="a_bare_string"),
        pytest.param({"de": []}, r"words\['de'\] is a mapping", id="a_language_without_a_table"),
        pytest.param({"de": {"app.count": 3}}, r"words\['de'\]\['app.count'\]", id="a_number_for_a_word"),
        pytest.param(
            {"de": {"app.songs": {"one": "Ein Lied", "other": 3}}},
            r"words\['de'\]\['app.songs'\]",
            id="a_number_for_a_plural_text",
        ),
    ],
)
def test_words_of_a_wrong_shape_are_refused_naming_the_place_before_the_page_is_asked(
    words: object, named: str
) -> None:
    page = cast("design.testing.RenderPassPage", None)
    wrong = cast("dict[str, Any]", {"words": words})

    with pytest.raises(TypeError, match=named):
        design.testing.assert_render_pass(page, language="de", **wrong)


@pytest.mark.parametrize(
    ("words", "handed"),
    [
        pytest.param(None, {}, id="none"),
        pytest.param(MappingProxyType[str, dict[str, str]]({}), {}, id="an_empty_mapping"),
        pytest.param(
            MappingProxyType({"de": MappingProxyType({"app.songs": MappingProxyType({"one": "Ein Lied"})})}),
            {"de": {"app.songs": {"one": "Ein Lied"}}},
            id="mappings_that_are_no_dicts",
        ),
    ],
)
def test_the_apps_words_reach_the_script_as_plain_tables(
    words: Mapping[str, Mapping[str, str | Mapping[str, str]]] | None, handed: dict[str, object]
) -> None:
    page = RecordingPage()

    design.testing.assert_render_pass(page, language="de", words=words)

    assert page.options["words"] == handed


def test_the_public_surface_is_the_render_pass_helper_and_its_sizes() -> None:
    """LANG-8."""
    assert sorted(design.testing.__all__) == ["RenderPassPage", "STANDARD_SIZES", "Size", "assert_render_pass"]
