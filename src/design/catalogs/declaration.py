"""Where a shipped unit keeps its catalogs and generated modules: the optional table of its pyproject.toml."""

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, TypeIs

from design.catalogs.catalog import LanguageTag

if TYPE_CHECKING:
    from collections.abc import Mapping

TABLE = "tool.design-catalogs"
PYPROJECT = "pyproject.toml"
KEYS = ("source", "catalogs", "typescript", "python", "messages", "templates")


class DeclarationError(Exception):
    """The declaration is malformed; the message is one sentence naming the table and the key."""


@dataclass(frozen=True)
class Declaration:
    """The source language, the paths the command works with, relative to the directory of the declaration, and
    whether the modules carry the message section and whether the templates module is written."""

    source: LanguageTag
    catalogs: Path
    typescript: Path
    python: Path | None
    messages: bool
    templates: bool


DEFAULT = Declaration(
    source=LanguageTag("de"),
    catalogs=Path("frontend/src/lib/catalogs"),
    typescript=Path("frontend/src/lib/words"),
    python=None,
    messages=False,
    templates=False,
)


def _string(table: Mapping[str, object], key: str) -> str | None:
    value = table.get(key)
    if value is not None and not isinstance(value, str):
        raise DeclarationError(f"{TABLE} {key} must be a string")
    return value


def _flag(table: Mapping[str, object], key: str, *, default: bool) -> bool:
    value = table.get(key, default)
    if not isinstance(value, bool):
        raise DeclarationError(f"{TABLE} {key} must be true or false")
    return value


def _path(table: Mapping[str, object], key: str) -> Path | None:
    value = _string(table, key)
    if value is None:
        return None
    path = Path(os.path.normpath(value))
    if path.is_absolute() or not path.parts or path.parts[0] == "..":
        raise DeclarationError(f"{TABLE} {key} must be a path inside the repository, not {value!r}")
    return path


def _source(table: Mapping[str, object]) -> LanguageTag:
    value = _string(table, "source")
    if value is None:
        return DEFAULT.source
    try:
        return LanguageTag(value)
    except ValueError as error:
        raise DeclarationError(f"{TABLE} source: {error}") from error


def _is_table(value: object) -> TypeIs[dict[str, object]]:
    """A TOML table: its keys are strings."""
    return isinstance(value, dict)


def declaration_from(pyproject: Mapping[str, object]) -> Declaration:
    """The declaration of a parsed pyproject.toml: its table over the defaults."""
    tool = pyproject.get("tool")
    table: object = tool.get("design-catalogs", {}) if _is_table(tool) else {}
    if not _is_table(table):
        raise DeclarationError(f"{TABLE} must be a table")
    if unknown := sorted(set(table) - set(KEYS)):
        raise DeclarationError(f"{TABLE} has the unknown key {unknown[0]!r}; its keys are {', '.join(KEYS)}")
    declaration = Declaration(
        source=_source(table),
        catalogs=_path(table, "catalogs") or DEFAULT.catalogs,
        typescript=_path(table, "typescript") or DEFAULT.typescript,
        python=_path(table, "python"),
        messages=_flag(table, "messages", default=DEFAULT.messages),
        templates=_flag(table, "templates", default=DEFAULT.templates),
    )
    if declaration.typescript == declaration.catalogs:
        raise DeclarationError(f"{TABLE} typescript must not be the catalogs directory {str(declaration.catalogs)!r}")
    if declaration.python is not None:
        if declaration.python == Path(PYPROJECT):
            raise DeclarationError(f"{TABLE} python must not be {PYPROJECT}, the file that holds the declaration")
        for key, directory in (("catalogs", declaration.catalogs), ("typescript", declaration.typescript)):
            if declaration.python.is_relative_to(directory):
                raise DeclarationError(f"{TABLE} python must lie outside the {key} directory {str(directory)!r}")
    return declaration


def _filesystem_problem(root: Path, path: Path, *, file: bool) -> str | None:
    """Why a path inside `root` cannot hold a file (or a directory): a file on the way or a thing of the wrong kind."""
    if blocking := next((parent for parent in path.parents if (root / parent).is_file()), None):
        return f"{blocking.as_posix()!r} is a file, so nothing can lie below it"
    if file and (root / path).is_dir():
        return f"{path.as_posix()!r} is a directory, not a file"
    if not file and (root / path).is_file():
        return f"{path.as_posix()!r} is a file, not a directory"
    return None


def _check_filesystem(root: Path, declaration: Declaration) -> None:
    for key, path, file in (
        ("catalogs", declaration.catalogs, False),
        ("typescript", declaration.typescript, False),
        ("python", declaration.python, True),
    ):
        if path is not None and (problem := _filesystem_problem(root, path, file=file)):
            raise DeclarationError(f"{TABLE} {key}: {problem}")


def _declaration_of_text(text: str, name: str) -> Declaration:
    """The declaration of the text of a pyproject.toml; `name` is the file in a message."""
    try:
        return declaration_from(tomllib.loads(text))
    except tomllib.TOMLDecodeError as error:
        raise DeclarationError(f"{name} is not valid TOML: {error}") from error


def catalog_directory(pyproject_text: str | None) -> PurePosixPath:
    """The catalogs directory a pyproject.toml declares, relative to its directory; the default without a table.

    `pyproject_text` is the text of the file, or None where there is none. Nothing is read from disk.
    """
    declaration = DEFAULT if pyproject_text is None else _declaration_of_text(pyproject_text, PYPROJECT)
    return PurePosixPath(declaration.catalogs.as_posix())


def read_declaration(root: Path) -> Declaration:
    """The declaration of the pyproject.toml in `root`; the default where there is none."""
    path = root / PYPROJECT
    if not path.is_file():
        return DEFAULT
    declaration = _declaration_of_text(path.read_text(encoding="utf-8"), str(path))
    _check_filesystem(root, declaration)
    return declaration
