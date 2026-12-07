from pathlib import PurePosixPath
from typing import TYPE_CHECKING

import pytest

import design.catalogs
from design.catalogs import (
    CatalogEntry,
    CatalogFileError,
    DeclarationError,
    ParsedCatalog,
    catalog_directory,
    parse_catalog,
)
from design.catalogs.declaration import DEFAULT
from design.catalogs.po_file import read_catalog, write_synced

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

PLURAL = 'msgctxt "table.seats"\nmsgid "Platz"\nmsgid_plural "Plätze"\nmsgstr[0] "Seat"\nmsgstr[1] ""\n'


@pytest.mark.parametrize(
    "pyproject_text",
    [
        pytest.param(None, id="no pyproject.toml"),
        pytest.param("", id="empty file"),
        pytest.param('[project]\nname = "app"\n', id="no table"),
        pytest.param('[tool.design-catalogs]\nsource = "en"\n', id="a table without catalogs"),
    ],
)
def test_catalog_directory_is_the_generators_default_where_nothing_declares_one(pyproject_text: str | None) -> None:
    """LANG-23."""
    assert catalog_directory(pyproject_text) == PurePosixPath(DEFAULT.catalogs.as_posix())


@pytest.mark.parametrize(
    ("declared", "directory"),
    [
        pytest.param("locales", "locales", id="plain"),
        pytest.param("web/./locales/", "web/locales", id="normal form"),
    ],
)
def test_catalog_directory_is_the_declared_directory_in_posix_form(declared: str, directory: str) -> None:
    """LANG-23."""
    text = f'[tool.design-catalogs]\ncatalogs = "{declared}"\n'

    assert catalog_directory(text) == PurePosixPath(directory)


@pytest.mark.parametrize(
    ("pyproject_text", "named"),
    [
        pytest.param("[tool.design-catalogs\n", "pyproject.toml is not valid TOML", id="invalid TOML"),
        pytest.param("[tool.design-catalogs]\ncatalogs = 3\n", "catalogs must be a string", id="wrong type"),
        pytest.param('[tool.design-catalogs]\ncatalogs = "../x"\n', "inside the repository", id="outside"),
        pytest.param('[tool.design-catalogs]\nother = "x"\n', "unknown key 'other'", id="unknown key"),
    ],
)
def test_catalog_directory_refuses_a_broken_pyproject_in_one_sentence(pyproject_text: str, named: str) -> None:
    with pytest.raises(DeclarationError, match=named):
        catalog_directory(pyproject_text)


def test_parse_catalog_returns_the_header_language_and_every_entry_in_file_order() -> None:
    content = (
        'msgid ""\nmsgstr ""\n"Language: de\\n"\n\n'
        'msgctxt "a.b"\nmsgid "Eins"\nmsgstr ""\n\n'
        '#, fuzzy\nmsgctxt "a.b"\nmsgid "Eins"\nmsgstr "One"\n\n' + PLURAL + '\nmsgid "Ohne"\nmsgstr "Without"\n'
    ).encode()

    assert parse_catalog(content, "de.po") == ParsedCatalog(
        language="de",
        entries=(
            CatalogEntry("a.b", "Eins", ("",), fuzzy=False),
            CatalogEntry("a.b", "Eins", ("One",), fuzzy=True),
            CatalogEntry("table.seats", "Platz", ("Seat", ""), fuzzy=False),
            CatalogEntry(None, "Ohne", ("Without",), fuzzy=False),
        ),
    )


@pytest.mark.parametrize(
    ("content", "kept"),
    [
        pytest.param(
            'msgid "a"\nmsgstr ""\n\n#~ msgid "b"\n#~ msgstr[0] ""\n#~ msgstr[1] "Geheim"\n',
            "a",
            id="obsolete entry with a second msgstr form",
        ),
        pytest.param(
            'msgid "a"\nmsgstr ""\n\n#~ msgid "b"\n#~ msgid_plural "c"\n#~ msgstr[2] "Geheim"\n',
            "a",
            id="obsolete plural entry with a third msgstr form",
        ),
    ],
)
def test_parse_catalog_leaves_out_an_obsolete_entry(content: str, kept: str) -> None:
    assert [entry.msgid for entry in parse_catalog(content.encode(), "x.po").entries] == [kept]


@pytest.mark.parametrize(
    ("content", "message"),
    [
        pytest.param(b'msgid "a"\nmsgstr "b\n', r"^de\.po:2: the string is not closed by a quote$", id="open string"),
        pytest.param(b'msgid "a"\nbogus "b"\n', r"^de\.po:2: Unknown or misformatted keyword$", id="invalid file"),
    ],
)
def test_parse_catalog_refuses_a_malformed_file_naming_the_file_and_the_line(content: bytes, message: str) -> None:
    with pytest.raises(CatalogFileError, match=message):
        parse_catalog(content, "de.po")


@pytest.mark.parametrize(
    ("content", "msgstr"),
    [
        pytest.param(
            'msgid "Platz"\nmsgid_plural "Plätze"\nmsgstr[0] "Seat"\n',
            ("Seat",),
            id="plural entry with one msgstr form",
        ),
        pytest.param(
            'msgid "Platz"\nmsgid_plural "Plätze"\nmsgstr[0] "a"\nmsgstr[1] "b"\nmsgstr[2] "c"\nmsgstr[3] "d"\n',
            ("a", "b", "c", "d"),
            id="plural entry with four msgstr forms",
        ),
        pytest.param(
            'msgid "a"\nmsgstr[0] ""\nmsgstr[1] "Geheim"\n',
            ("", "Geheim"),
            id="singular entry with a second msgstr form",
        ),
        pytest.param('msgid "a"\nmsgstr[1] "B"\n', ("", "B"), id="singular entry with only msgstr[1]"),
        pytest.param('msgid "a"\nmsgid_plural "b"\nmsgstr[1] "B"\n', ("", "B"), id="plural entry with only msgstr[1]"),
        pytest.param(
            'msgid "a"\nmsgid_plural "b"\nmsgstr[0] "A"\nmsgstr[2] "C"\n',
            ("A", "", "C"),
            id="plural entry with a gap between its msgstr forms",
        ),
    ],
)
def test_parse_catalog_returns_the_msgstr_forms_an_entry_writes(content: str, msgstr: tuple[str, ...]) -> None:
    entry = parse_catalog(content.encode(), "de.po").entries[0]

    assert entry.msgstr == msgstr


def test_the_generators_path_reading_accepts_a_singular_entry_with_a_second_msgstr_form(tmp_path: Path) -> None:
    path = tmp_path / "en.po"
    path.write_text('msgctxt "a.b"\nmsgid "a"\nmsgstr[0] ""\nmsgstr[1] "Geheim"\n', encoding="utf-8")

    (entry,) = read_catalog(path).entries

    assert (entry.translation, entry.plural) == ("", False)


def _sync_empty(path: Path) -> None:
    write_synced(path, ())


@pytest.mark.parametrize(
    "content",
    [
        pytest.param('msgid "a"\nmsgid_plural "b"\nmsgstr[0] "A"\nmsgstr[2] "C"\n', id="plural entry with a gap"),
        pytest.param(
            'msgid "a"\nmsgid_plural "b"\nmsgstr[0] "A"\nmsgstr[1] "B"\nmsgstr[2] "C"\n', id="plural entry, three forms"
        ),
        pytest.param('#~ msgid "a"\n#~ msgid_plural "b"\n#~ msgstr[2] "C"\n', id="obsolete plural entry"),
    ],
)
@pytest.mark.parametrize(
    "reading",
    [
        pytest.param(read_catalog, id="read_catalog"),
        pytest.param(_sync_empty, id="write_synced"),
    ],
)
def test_the_generators_path_reading_refuses_a_plural_entry_with_a_msgstr_form_beyond_the_second(
    tmp_path: Path, content: str, reading: Callable[[Path], object]
) -> None:
    path = tmp_path / "en.po"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(CatalogFileError, match=r"en\.po:"):
        reading(path)


def test_the_package_exports_the_readers_and_their_records_alone() -> None:
    assert set(design.catalogs.__all__) == {
        "CatalogEntry",
        "CatalogFileError",
        "DeclarationError",
        "ParsedCatalog",
        "catalog_directory",
        "parse_catalog",
    }


def test_the_package_raises_attribute_error_naming_an_unknown_name() -> None:
    with pytest.raises(AttributeError, match="no_such_name"):
        _ = design.catalogs.no_such_name
