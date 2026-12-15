from pathlib import Path

import pytest

from design.catalogs.catalog import LanguageTag
from design.catalogs.declaration import DEFAULT, Declaration, DeclarationError, declaration_from, read_declaration


def declared(**table: object) -> Declaration:
    return declaration_from({"tool": {"design-catalogs": table}})


def test_declaration_without_the_table_is_the_default() -> None:
    assert declaration_from({"project": {"name": "skat"}}) == DEFAULT
    assert declaration_from({}) == DEFAULT
    assert declaration_from({"tool": {"ruff": {}}}) == DEFAULT
    assert declaration_from({"tool": "ruff"}) == DEFAULT


def test_default_declares_no_python_module() -> None:
    assert DEFAULT.python is None


@pytest.mark.parametrize("key", ["messages", "templates"])
@pytest.mark.parametrize(
    ("value", "on"),
    [
        pytest.param(None, False, id="without the key it is off"),
        pytest.param(False, False, id="false turns it off"),
        pytest.param(True, True, id="true turns it on"),
    ],
)
def test_declaration_turns_a_generated_part_on_by_its_key_and_off_without_it(
    key: str, value: bool | None, on: bool
) -> None:
    assert getattr(declared(**({} if value is None else {key: value})), key) is on


def test_declaration_takes_every_key_from_the_table_and_the_rest_from_the_default() -> None:
    declaration = declared(source="en", python="src/app/words.py")

    assert declaration == Declaration(
        source=LanguageTag("en"),
        catalogs=DEFAULT.catalogs,
        typescript=DEFAULT.typescript,
        python=Path("src/app/words.py"),
        messages=False,
        templates=False,
    )
    assert declared(catalogs="locales", typescript="web/words").catalogs == Path("locales")
    assert declared(catalogs="locales", typescript="web/words").typescript == Path("web/words")


@pytest.mark.parametrize(
    ("value", "path"), [("frontend/../src/words", "src/words"), ("./words", "words"), ("words/", "words")]
)
def test_declaration_reads_a_path_inside_the_repository_in_its_normal_form(value: str, path: str) -> None:
    assert declared(typescript=value).typescript == Path(path)


@pytest.mark.parametrize(
    ("table", "named"),
    [
        pytest.param({"sources": "de"}, "sources", id="unknown key"),
        pytest.param({"source": 1}, "source", id="source of the wrong type"),
        pytest.param({"catalogs": ["a"]}, "catalogs", id="catalogs of the wrong type"),
        pytest.param({"typescript": True}, "typescript", id="typescript of the wrong type"),
        pytest.param({"python": 3.5}, "python", id="python of the wrong type"),
        pytest.param({"messages": "true"}, "messages", id="messages as a string"),
        pytest.param({"messages": 1}, "messages", id="messages as a number"),
        pytest.param({"templates": "true"}, "templates", id="templates as a string"),
        pytest.param({"templates": 1}, "templates", id="templates as a number"),
        pytest.param({"source": "DE"}, "source", id="source that is no language tag"),
        pytest.param({"catalogs": "/etc/catalogs"}, "catalogs", id="absolute path"),
        pytest.param({"typescript": "../words"}, "typescript", id="path above the repository"),
        pytest.param({"typescript": "a/../../words"}, "typescript", id="path leaving the repository by a detour"),
        pytest.param({"python": ""}, "python", id="empty path"),
        pytest.param({"python": "."}, "python", id="the repository itself"),
        pytest.param({"python": "pyproject.toml"}, "python", id="the declaration's own file"),
        pytest.param({"python": "./pyproject.toml"}, "python", id="the declaration's own file by a detour"),
        pytest.param({"python": "frontend/src/lib/catalogs/de.po"}, "python", id="python in the catalogs directory"),
        pytest.param({"typescript": "frontend/src/lib/catalogs"}, "typescript", id="typescript naming the catalogs"),
        pytest.param(
            {"catalogs": "locales", "typescript": "./locales/"}, "typescript", id="typescript naming declared catalogs"
        ),
        pytest.param(
            {"catalogs": "locales", "python": "locales/words.py"},
            "python",
            id="python in a declared catalogs directory",
        ),
    ],
)
def test_declaration_fails_in_one_sentence_naming_the_table_and_the_key(table: dict[str, object], named: str) -> None:
    with pytest.raises(DeclarationError) as error:
        declared(**table)

    message = str(error.value)
    assert "tool.design-catalogs" in message
    assert named in message
    assert "\n" not in message


def test_declaration_fails_naming_the_table_when_it_is_no_table() -> None:
    with pytest.raises(DeclarationError, match=r"tool\.design-catalogs must be a table"):
        declaration_from({"tool": {"design-catalogs": "words"}})


def test_read_declaration_reads_the_table_of_the_root_pyproject(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text('[tool.design-catalogs]\nsource = "en"\n', encoding="utf-8")

    assert read_declaration(tmp_path).source == LanguageTag("en")


def test_read_declaration_without_a_pyproject_is_the_default(tmp_path: Path) -> None:
    assert read_declaration(tmp_path) == DEFAULT


def test_read_declaration_fails_naming_a_pyproject_that_is_no_toml(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[tool\n", encoding="utf-8")

    with pytest.raises(DeclarationError, match=r"pyproject\.toml"):
        read_declaration(tmp_path)


@pytest.mark.parametrize(
    ("table", "existing_file", "existing_directory", "named"),
    [
        pytest.param({"python": "src"}, None, "src", "python", id="python that is a directory"),
        pytest.param({"python": "src/app/words.py"}, "src", None, "python", id="python whose parent is a file"),
        pytest.param({"catalogs": "locales"}, "locales", None, "catalogs", id="catalogs that is a file"),
        pytest.param({"typescript": "web/words"}, "web", None, "typescript", id="typescript below a file"),
    ],
)
def test_read_declaration_fails_in_one_sentence_naming_the_table_and_the_key_of_a_path_the_filesystem_refuses(
    tmp_path: Path,
    table: dict[str, str],
    existing_file: str | None,
    existing_directory: str | None,
    named: str,
) -> None:
    (tmp_path / "pyproject.toml").write_text(
        "[tool.design-catalogs]\n" + "".join(f'{key} = "{value}"\n' for key, value in table.items()), encoding="utf-8"
    )
    if existing_file:
        (tmp_path / existing_file).write_text("", encoding="utf-8")
    if existing_directory:
        (tmp_path / existing_directory).mkdir()

    with pytest.raises(DeclarationError) as error:
        read_declaration(tmp_path)

    message = str(error.value)
    assert f"tool.design-catalogs {named}" in message
    assert "\n" not in message


def test_read_declaration_takes_declared_paths_that_do_not_exist_yet(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text('[tool.design-catalogs]\npython = "src/app/words.py"\n', encoding="utf-8")

    assert read_declaration(tmp_path).python == Path("src/app/words.py")
