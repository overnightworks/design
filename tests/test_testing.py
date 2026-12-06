import pytest

import design.testing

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


def test_a_consumers_pyright_strict_accepts_a_sync_page_and_frame(diagnostics):
    assert diagnostics(consumer=SYNC_PAGE_AND_FRAME) == []


def test_a_consumers_pyright_strict_rejects_an_async_page_which_the_check_does_not_support_yet(diagnostics):
    (finding,) = diagnostics(consumer=ASYNC_PAGE)

    assert finding.startswith("reportArgumentType")


def test_an_async_page_that_no_type_checker_stopped_is_refused_naming_the_async_api():
    class AsyncPage:
        async def evaluate(self, expression, /):
            return []

    page = AsyncPage()

    with pytest.raises(TypeError, match="async"):
        design.testing.assert_render_pass(page, language="de")


def test_a_script_that_is_not_one_exported_function_is_refused(monkeypatch, tmp_path):
    (tmp_path / "render-pass.js").write_text("export const renderPass = () => [];", encoding="utf-8")
    monkeypatch.setattr(design.testing, "files", lambda _package: tmp_path)

    with pytest.raises(ValueError, match="renderPass"):
        design.testing.assert_render_pass(None, language="de")


@pytest.mark.parametrize("argument", ["keys", "allow_overflow"])
def test_a_bare_string_for_a_collection_of_strings_is_refused_instead_of_split_into_characters(argument):
    with pytest.raises(TypeError, match=argument):
        design.testing.assert_render_pass(None, language="de", **{argument: "board.title"})


def test_the_public_surface_is_the_render_pass_helper_and_its_sizes():
    """LANG-8."""
    assert sorted(design.testing.__all__) == ["RenderPassPage", "STANDARD_SIZES", "Size", "assert_render_pass"]
