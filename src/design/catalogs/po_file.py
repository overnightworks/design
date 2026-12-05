"""The boundary to Babel and the filesystem: catalogs and plural rules are read, generated modules read and written."""

import re
from io import BytesIO
from typing import TYPE_CHECKING, Any, NamedTuple, Protocol, override

from babel import Locale, UnknownLocaleError
from babel.messages.catalog import Catalog, Message
from babel.messages.pofile import PoFileError, PoFileParser, generate_po

from design.catalogs.catalog import (
    CatalogEntry,
    LanguageTag,
    ParsedCatalog,
    PluralBranch,
    PluralCategories,
    PluralCategory,
    PluralRule,
    RawCatalog,
    RawEntry,
)
from design.catalogs.declaration import TABLE

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path


# The operands of a whole count: n and i are the absolute count, the fraction and exponent operands are zero.
WHOLE_COUNT_OPERANDS = {"n": "n", "i": "n", "v": "0", "w": "0", "f": "0", "t": "0", "c": "0", "e": "0"}
STRING_LINE = re.compile(rb'^(?:msg\w+(?:\[\d+\])?\s+)?"(?:[^"\\]|\\.)*"')
LANGUAGE_FIELD = "Language:"
FUZZY = "fuzzy"
# Babel's own width, fixed here so that the layout of a written catalog never depends on a default.
LINE_WIDTH = 76


class CatalogFileError(Exception):
    """A catalog file that cannot be read; the message names the file and, when known, the line."""


class _ReadEntry(NamedTuple):
    """An entry as Babel built it and every msgstr form its file wrote, one per index up to the highest."""

    message: Message
    msgstr: tuple[str, ...]


class _EveryEntry(Catalog):
    """A catalog that keeps every entry in file order.

    Babel's own catalog merges entries with the same msgctxt and msgid, and treats an empty msgid
    as the header, so a duplicate or an empty entry would never reach a check.

    Bounded, a plural entry holds Babel's default two forms and a higher index is refused, as the generator reads.
    Otherwise it holds as many as its highest index writes.
    """

    def __init__(self, *, bounded: bool) -> None:
        super().__init__()
        self.entries: list[_ReadEntry] = []
        self.bounded = bounded
        self.being_read: tuple[str, ...] = ()

    @property
    def num_plurals(self) -> int:
        """The forms Babel allocates and bounds an entry's msgstr by."""
        return super().num_plurals if self.bounded else len(self.being_read)

    @override
    def __setitem__(self, id: str | list[str] | tuple[str, ...], message: Message) -> None:
        self.entries.append(_ReadEntry(message, self.being_read))


class _Normalized(Protocol):
    """Babel's normalized string, which gives the text back."""

    def denormalize(self) -> str: ...


class _WrittenFlagsParser(PoFileParser):
    """Babel's parser, which leaves an entry the flags its file wrote and records every msgstr form it wrote.

    Babel's message adds `python-brace-format` to every text with a gap, so a catalog written back would change
    entries that were not touched. Its singular entry keeps one msgstr form and its plural entry as many as the
    catalog's plural count.
    """

    catalog: _EveryEntry
    flags: list[str]
    translations: list[tuple[int, _Normalized]]

    def _add_message(self) -> None:
        written = set(self.flags)
        by_index = {index: text.denormalize() for index, text in self.translations}
        self.catalog.being_read = tuple(by_index.get(index, "") for index in range(max(by_index) + 1))
        known = len(self.catalog.entries)
        super()._add_message()
        if len(self.catalog.entries) > known:
            self.catalog.entries[-1].message.flags = written


def _require_closed_strings(name: str, content: bytes) -> None:
    """Babel cuts the last character off a string whose closing quote is missing, so no error would show."""
    for number, line in enumerate(content.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith((b"msg", b'"')) and not STRING_LINE.fullmatch(stripped):
            raise CatalogFileError(f"{name}:{number}: the string is not closed by a quote")


def _header_language(header: str) -> str | None:
    return next(
        (
            line.removeprefix(LANGUAGE_FIELD).strip(" ")
            for line in header.split("\n")
            if line.startswith(LANGUAGE_FIELD)
        ),
        None,
    )


def _parse_bytes(content: bytes, name: str, *, ignore_obsolete: bool, bounded: bool = True) -> tuple[str, _EveryEntry]:
    """The text of a catalog file's bytes and its entries, the header first where it has one.

    `name` is the file in a message.
    """
    catalog = _EveryEntry(bounded=bounded)
    try:
        text = content.decode("utf-8")
        _require_closed_strings(name, content)
        _WrittenFlagsParser(catalog, ignore_obsolete=ignore_obsolete, abort_invalid=True).parse(BytesIO(content))
    except UnicodeDecodeError:
        raise CatalogFileError(f"{name}: the catalog is not valid UTF-8") from None
    except PoFileError as error:
        problem = error.args[0].removesuffix(f" on {error.lineno}")
        raise CatalogFileError(f"{name}:{error.lineno + 1}: {problem}") from error
    return text, catalog


def _parse(path: Path, *, ignore_obsolete: bool) -> tuple[str, _EveryEntry]:
    """The text of a catalog file and its entries, the header first where it has one."""
    try:
        content = path.read_bytes()
    except FileNotFoundError:
        raise CatalogFileError(f"{path}: the source catalog is missing; {TABLE} source names its language") from None
    return _parse_bytes(content, str(path), ignore_obsolete=ignore_obsolete)


def _holds_header(entries: list[_ReadEntry]) -> bool:
    return bool(entries) and entries[0].message.context is None and not entries[0].message.id


def _forms(value: str | Sequence[str] | None) -> tuple[str, ...]:
    return (value,) if isinstance(value, str) else tuple(value or ())


def _entry(entry: _ReadEntry) -> CatalogEntry:
    message = entry.message
    msgid, *plural = _forms(message.id)
    return CatalogEntry(message.context, msgid, plural[0] if plural else None, entry.msgstr, fuzzy=bool(message.fuzzy))


def _body(catalog: _EveryEntry) -> tuple[str | None, list[_ReadEntry]]:
    """The language the header names, where there is one, and the entries below it."""
    entries = catalog.entries
    if not _holds_header(entries):
        return None, entries
    return _header_language(str(entries[0].message.string)), entries[1:]


def parse_catalog(content: bytes, name: str) -> ParsedCatalog:
    """The strict parse of a catalog file's bytes: the language of its header and every entry in file order.

    The file is parsed as design-catalogs parses it: strict UTF-8, closed strings and Babel's invalid-file errors; an
    obsolete (`#~`) entry is left out. Every msgstr form an entry writes is returned, however many. A malformed file
    raises `CatalogFileError`, whose message names `name` and, where known, the line. Nothing is read from disk.
    """
    language, entries = _body(_parse_bytes(content, name, ignore_obsolete=True, bounded=False)[1])
    return ParsedCatalog(language, tuple(map(_entry, entries)))


def read_catalog(path: Path) -> RawCatalog:
    language, entries = _body(_parse(path, ignore_obsolete=True)[1])
    return RawCatalog(
        language,
        tuple(
            RawEntry(
                entry.message.context,
                _forms(entry.message.id)[0],
                _forms(entry.message.string)[0],
                bool(entry.message.fuzzy),
                plural=not isinstance(entry.message.id, str),
            )
            for entry in entries
        ),
    )


def _locale(language: LanguageTag) -> Locale | None:
    try:
        return Locale.parse(language.value, sep="-")
    except UnknownLocaleError:
        return None


def plural_categories(language: LanguageTag, catalog: Path) -> PluralCategories:
    """The CLDR plural categories a language needs, as Babel holds them, and `other`; `catalog` is its file."""
    if (locale := _locale(language)) is None:
        raise CatalogFileError(f"{catalog}: Babel has no CLDR plural rules for {language.value}")
    return frozenset({PluralCategory.OTHER, *map(PluralCategory, locale.plural_form.tags)})


# A node of Babel's parsed plural rule: its operator and the operands, which are nodes, a method name or a range list.
type _RuleNode = tuple[str, tuple[Any, ...]]


def _compile_rule(node: _RuleNode) -> str:
    """A node of a plural rule as Python for whole counts: the module needs no Babel helper to run it.

    A whole count is its own integer part and has no fraction, so `in` and `within` are one range test, the modulo of
    a non-negative count is Python's, and what only the zero operands decide is folded into `True` or `False`.
    """
    match node:
        case ("and", (left, right)):
            return _join("and", _compile_rule(left), _compile_rule(right), neutral="True")
        case ("or", (left, right)):
            return _join("or", _compile_rule(left), _compile_rule(right), neutral="False")
        case ("not", (relation,)):
            return _compile_not(relation)
        case ("mod", (left, right)):
            left, right = _compile_rule(left), _compile_rule(right)
            return str(int(left) % int(right)) if left.isdigit() and right.isdigit() else f"({left} % {right})"
        case ("relation", (_method, expression, range_list)):
            subject, bounds = _compile_rule(expression), _bounds(range_list)
            if subject.isdigit():
                return str(any(int(low) <= int(subject) <= int(high) for low, high in bounds))
            tests = (f"{subject} == {low}" if low == high else f"{low} <= {subject} <= {high}" for low, high in bounds)
            return f"({' or '.join(tests)})"
        case ("value", (value,)):
            return str(value)
        case (operand, _):
            return WHOLE_COUNT_OPERANDS[operand]


def _compile_not(relation: _RuleNode) -> str:
    """CLDR negates a relation only (`!=`, `not in`); a single value reads as `!=`."""
    _operator, (_method, expression, range_list) = relation
    subject, (bound, *further) = _compile_rule(expression), _bounds(range_list)
    if not further and bound[0] == bound[1] and not subject.isdigit():
        return f"({subject} != {bound[0]})"
    compiled = _compile_rule(relation)
    return {"True": "False", "False": "True"}.get(compiled, f"(not {compiled})")


def _bounds(range_list: tuple[Any, list[tuple[_RuleNode, _RuleNode]]]) -> list[tuple[str, str]]:
    return [(_compile_rule(low), _compile_rule(high)) for low, high in range_list[1]]


def _join(operator: str, left: str, right: str, *, neutral: str) -> str:
    """`left` and `right` joined by `and` (neutral `True`) or `or` (neutral `False`); a constant is folded."""
    if neutral in {left, right}:
        return right if left == neutral else left
    absorbing = str(neutral != "True")
    return absorbing if absorbing in {left, right} else f"({left} {operator} {right})"


def plural_rule(language: LanguageTag) -> PluralRule:
    """The CLDR rule of a language for whole counts, as Babel's compiler writes it; none where Babel has no rules."""
    if (locale := _locale(language)) is None:
        return ()
    return tuple(PluralBranch(PluralCategory(tag), _compile_rule(ast)) for tag, ast in locale.plural_form.abstract)


def list_files(directory: Path) -> tuple[Path, ...]:
    """The files of a directory by name; none when it does not exist."""
    return tuple(sorted(path for path in directory.iterdir() if path.is_file())) if directory.is_dir() else ()


def read_module(path: Path) -> str | None:
    """The text of a generated module, or None when it does not exist."""
    return path.read_text(encoding="utf-8") if path.is_file() else None


def write_module(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _header_text(text: str) -> str:
    """The header of a catalog as the file wrote it: its first line to the last string of its `msgstr`.

    Babel's parser skips blank lines, so a string may follow its `msgstr` after some.
    """
    lines = text.splitlines()
    end = next(number for number, line in enumerate(lines) if line.lstrip().startswith("msgstr")) + 1
    following = end
    while following < len(lines) and (not lines[following].strip() or lines[following].lstrip().startswith('"')):
        following += 1
        if lines[following - 1].lstrip().startswith('"'):
            end = following
    return "\n".join(lines[:end]) + "\n\n"


def write_synced(path: Path, entries: tuple[RawEntry, ...]) -> None:
    """Writes the entries as the catalog's content, below its header as it was.

    An entry the file holds keeps its comments and flags; its text, translation and fuzzy mark are the entry's. The
    others are written new, without flags but the fuzzy mark. The body goes through Babel's writer: lines are wrapped
    at the fixed width, line endings become LF, the file ends in a blank line, and `#~` obsolete entries stay as
    messages without their flags and extracted comments; a `#|` previous-msgid comment is written as a translator
    comment (`# | msgid "..."`).
    """
    text, parsed = _parse(path, ignore_obsolete=False)
    has_header = _holds_header(parsed.entries)
    held = {entry.message.context: entry.message for entry in parsed.entries[has_header:]}
    catalog = Catalog()
    for raw in entries:
        message = held.get(raw.context) or Message(raw.text, context=raw.context)
        written: set[str] = held[raw.context].flags if raw.context in held else set()
        message.id, message.string = raw.text, raw.translation
        message.flags = (written - {FUZZY}) | ({FUZZY} if raw.fuzzy else set())
        catalog[raw.text] = message
    catalog.obsolete.update(parsed.obsolete)
    body = "".join(generate_po(catalog, omit_header=True, width=LINE_WIDTH))
    with path.open("w", encoding="utf-8") as catalog_file:
        catalog_file.write((_header_text(text) if has_header else "") + body)
