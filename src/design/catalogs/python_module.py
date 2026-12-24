"""The Python module of every catalog: the keys and languages as types, the words, the plural rules and the lookup."""

import keyword
from typing import TYPE_CHECKING, NamedTuple

from design.catalogs.catalog import (
    COUNT,
    Entry,
    Family,
    PluralCategory,
    templates_of,
    words_of,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Sequence

    from design.catalogs.catalog import Catalog, LanguageTag, PluralRule, SourceCatalog, TranslationCatalog

HEADER = "# Generated from the catalogs by design-catalogs. Do not edit."
# `ruff format` rewrites `repr`'s single quotes and folds a one-element subscript onto one line despite its
# trailing comma, so the module keeps the layout this renderer gives it.
KEEP_LAYOUT = "# fmt: off"
# The lookup fills the gaps with `str.format`, which reads `{{` and `}}` as the catalog does. The count is written
# as plain digits: the grouping and digits of `Intl.NumberFormat` need the CLDR data of the language at run time.
# `language` and `key` are positional-only, so a gap may carry either name.
LOOKUP = """\


def _check_count(key: Key, name: str, count: object, /) -> int:
    if isinstance(count, bool) or not isinstance(count, int):
        raise TypeError(f'{key!r}: the gap {name!r} takes an integer, not {count!r}')
    return count


def _sentence(language: Language, key: Key, values: Mapping[str, str | int], /) -> str:
    if language not in WORDS:
        raise KeyError(f'unknown language {language!r}; the languages are {list(LANGUAGES)}')
    if key not in WORDS[language]:
        family: str = key.rpartition('.')[0]
        is_family = any(name == family and not isinstance(entry, str) for name, entry in WORDS[language].items())
        hint = f'; a plural family is named by its family key {family!r}' if is_family else ''
        raise KeyError(f'unknown key {key!r}{hint}')
    words = WORDS[language][key]
    raw_count = values.get('count')
    count = None if raw_count is None else _check_count(key, 'count', raw_count)
    if isinstance(words, str):
        sentence, counted = words, False
    elif count is None:
        raise TypeError(f'{key!r} is a plural family: pass count')
    else:
        category = plural_category(language, count)
        sentence, counted = words[category], True
    named = {name for _, name, _, _ in Formatter().parse(sentence) if name is not None}
    # A family's sentence may leave out the count.
    unknown = values.keys() - named - ({'count'} if counted else set())
    if missing := named - values.keys():
        raise TypeError(f'{key!r} in {language!r} is missing the gaps {sorted(missing)}')
    if unknown:
        raise TypeError(f'{key!r} in {language!r} has no gaps {sorted(unknown)}')
    return sentence.format(**values)


def text(language: Language, key: Key, /, *, count: int | None = None, **gaps: str) -> str:
    return _sentence(language, key, gaps if count is None else {**gaps, 'count': count})
"""
# A message holds the count as a number and every other gap as a string; a bool is no count, as JSON would write it
# as `true`.
CHECK_VALUES = """\


def _check_values(key: Key, values: Mapping[str, str | int], /) -> None:
    for name, value in values.items():
        if not isinstance(cast('object', name), str):
            raise TypeError(f'{key!r}: the gap name {name!r} is no string')
        if name == 'count':
            _check_count(key, name, value)
        elif not isinstance(value, str):
            raise TypeError(f'{key!r}: the gap {name!r} takes a string, not {value!r}')
"""
MESSAGE_FUNCTIONS = """\


def _check_shape(key: object, values: object, shown: object, /) -> None:
    if not isinstance(key, str) or not isinstance(values, Mapping):
        raise TypeError(f'a message is a key and its values, not {shown!r}')


def message_of(key: MessageKey, values: Mapping[str, str | int], /) -> Message:
    _check_shape(key, values, (key, values))
    if key in _MARKED_KEYS:
        raise TypeError(f'{key!r} has a marked part, which a message does not carry')
    _check_values(key, values)
    _sentence(SOURCE_LANGUAGE, key, values)
    return {'key': key, 'values': dict(values)}


def message_text(language: Language, message: Message, /) -> str:
    stored = cast('object', message)
    row: Mapping[object, object] = cast('Mapping[object, object]', stored) if isinstance(stored, Mapping) else {}
    _check_shape(row.get('key'), row.get('values'), message)
    _check_values(message['key'], message['values'])
    return _sentence(language, message['key'], message['values'])
"""
# The constructors are built from the words the module already holds, so it lists no key a second time. `key` is
# positional-only, so a gap may carry that name. It is any string, because where no key is marked `Key` and
# `MessageKey` are the same, and a strict type checker refuses the cast from one to the other as redundant.
CONSTRUCTORS = """\


def _construct(key: str, /, **values: str | int) -> Message:
    return message_of(cast('MessageKey', key), values)


message: Final = cast(
    '_Messages',
    {key: partial(_construct, key) for key in WORDS[SOURCE_LANGUAGE] if key not in _MARKED_KEYS},
)
"""


def _lines(items: Iterable[str], indent: int = 1) -> str:
    return "".join(f"{'    ' * indent}{item},\n" for item in items)


def _word(key: str, template: str | dict[str, str]) -> str:
    if isinstance(template, str):
        return f"{key!r}: {template!r}"
    sentences = _lines((f"{category!r}: {text!r}" for category, text in template.items()), indent=3)
    return f"{key!r}: {{\n{sentences}        }}"


def _words(catalog: Catalog) -> str:
    entries = _lines((_word(key, template) for key, template in templates_of(catalog.entries).items()), indent=2)
    return f"    {catalog.language.value!r}: {{\n{entries}    }},\n"


def _case(catalog: Catalog, rule: PluralRule) -> str:
    branches = "".join(
        f"            if {branch.condition}:\n                return {branch.category.value!r}\n" for branch in rule
    )
    return f"        case {catalog.language.value!r}:\n{branches}            return {PluralCategory.OTHER.value!r}\n"


def _plural_category(catalogs: Sequence[Catalog], rule_of: Callable[[LanguageTag], PluralRule]) -> str:
    """The function giving the CLDR category of a whole count, one case per language, written from its rule."""
    rules = [rule_of(catalog.language) for catalog in catalogs]
    cases = "".join(_case(catalog, rule) for catalog, rule in zip(catalogs, rules, strict=True))
    absolute = "    n = abs(count)\n" if any(rules) else ""
    return f"def plural_category(language: Language, count: int) -> Category:\n{absolute}    match language:\n{cases}"


def _signature(word: Entry | Family) -> frozenset[str]:
    """The gaps a message of the word takes: a family always takes its count."""
    return word.gaps | ({COUNT} if isinstance(word, Family) else frozenset[str]())


def _field_type(name: str) -> str:
    return "int" if name == COUNT else "str"


def _values_type(ordinal: int, names: frozenset[str]) -> str:
    """The values a message of one gap set takes, as the TypedDict its constructor unpacks.

    A gap named after a Python keyword is no class field, so its set takes the functional form.
    """
    name = f"_Values{ordinal}"
    fields = sorted(names)
    if any(map(keyword.iskeyword, fields)):
        items = ", ".join(f"{field!r}: {_field_type(field)}" for field in fields)
        return f"{name} = TypedDict({name!r}, {{{items}}})\n"
    return f"class {name}(TypedDict):\n" + "".join(f"    {field}: {_field_type(field)}\n" for field in fields)


def _constructor_type(ordinal: int, names: frozenset[str]) -> str:
    """The Protocol of the constructor for one gap set, after the values type it unpacks; a set without gaps takes no
    values."""
    values_type = f"{_values_type(ordinal, names)}\n\n" if names else ""
    values = f", **values: Unpack[_Values{ordinal}]" if names else ""
    return (
        f"\n\n{values_type}class _Constructor{ordinal}(Protocol):\n    def __call__(self, /{values}) -> Message: ...\n"
    )


def _messages_type(message_words: list[Entry | Family], ordinals: dict[frozenset[str], int]) -> str:
    """The type of `message`: the constructor of every key a message may name, under that literal key.

    A literal key picks its gaps through a TypedDict and not through an `@overload` per gap set: mypy checks the
    overlaps of only a limited number of overloads and refuses a function with more.
    """
    fields = _lines(f"{word.key.value!r}: ReadOnly[_Constructor{ordinals[_signature(word)]}]" for word in message_words)
    return f"\n\n_Messages = TypedDict('_Messages', {{\n{fields}}})\n"


def _split_marked(words: tuple[Entry | Family, ...]) -> tuple[list[Entry | Family], list[Entry | Family]]:
    """The words a message may name, and the marked ones it refuses (a marked text is no message)."""
    message_words = [word for word in words if not word.markers]
    marked_words = [word for word in words if word.markers]
    return message_words, marked_words


class _MessageSection(NamedTuple):
    """What the message adds to the module: its members and key type, the `typing` names, and whether the members
    test against `Mapping` at run time."""

    members: str
    key_type: str
    typing_names: frozenset[str]
    mapping_at_runtime: bool


def _message_section(
    message_words: list[Entry | Family], marked_words: list[Entry | Family], *, messages: bool
) -> _MessageSection:
    """The members of the module that build, check and word the server's message and the `typing` names they use.
    The message checks (`_check_shape`, `message_text`) test against `Mapping` at run time. A module without
    `messages` has none."""
    if not messages or not message_words:
        return _MessageSection("", "", frozenset(), mapping_at_runtime=False)
    gap_sets = dict.fromkeys(map(_signature, message_words))
    ordinals = {names: ordinal for ordinal, names in enumerate(gap_sets, start=1)}
    marked = _lines(repr(word.key.value) for word in marked_words)
    marked_keys = f"frozenset({{\n{marked}}})" if marked else "frozenset()"
    types = "".join(_constructor_type(ordinal, names) for names, ordinal in ordinals.items())
    section = (
        f"\n\n_MARKED_KEYS: Final[frozenset[str]] = {marked_keys}\n\n\n"
        "class Message(TypedDict):\n"
        '    """The token of a text for a person: a catalog key and its values."""\n\n'
        "    key: MessageKey\n"
        "    values: dict[str, str | int]\n"
        f"{CHECK_VALUES}{types}{_messages_type(message_words, ordinals)}{MESSAGE_FUNCTIONS}{CONSTRUCTORS}"
    )
    names = {"Protocol", "ReadOnly", "TypedDict", "cast"}
    if any(gap_sets):
        names.add("Unpack")
    message_keys = _lines(repr(word.key.value) for word in message_words)
    key_type = f"type MessageKey = Literal[\n{message_keys}]\n"
    return _MessageSection(section, key_type, frozenset(names), mapping_at_runtime=True)


def render(
    source: SourceCatalog,
    translations: Sequence[TranslationCatalog],
    rule_of: Callable[[LanguageTag], PluralRule],
    *,
    messages: bool,
) -> str:
    """The module of the source and its translations, in this order, every text `repr`-quoted and
    without its markers.

    A plural family is one key; `rule_of` gives the plural rule of a language, which the module holds as code. The
    server's message section is written only with `messages`.
    """
    catalogs = (source, *translations)
    words = words_of(source.entries)
    languages = _lines(repr(catalog.language.value) for catalog in catalogs)
    keys = tuple(word.key.value for word in words)
    key_type = f"Literal[\n{_lines(map(repr, keys))}]" if keys else "Never"
    categories = _lines(repr(category.value) for category in PluralCategory)
    message_words, marked_words = _split_marked(words)
    message = _message_section(message_words, marked_words, messages=messages)
    # `Mapping` is imported at run time where the module tests against it, else for the annotations alone.
    mapping = "from collections.abc import Mapping\n"
    runtime_import, guarded_import = (
        (mapping, "") if message.mapping_at_runtime else ("", f"if TYPE_CHECKING:\n    {mapping}\n")
    )
    imported = {
        "Final",
        "Literal",
        *message.typing_names,
        *(() if message.mapping_at_runtime else ("TYPE_CHECKING",)),
        *(() if keys else ("Never",)),
    }
    typing_names = ", ".join(sorted(imported, key=lambda name: (not name.isupper(), name[0].islower(), name)))
    partial_import = "from functools import partial\n" if message.members else ""
    # `Final` on WORDS would narrow its type to the literal below, and a catalog without a plural family or without a
    # gap then makes a branch of `text` unnecessary for a strict type checker.
    return (
        f"{HEADER}\n{KEEP_LAYOUT}\n"
        f"{runtime_import}"
        f"{partial_import}"
        "from string import Formatter\n"
        f"from typing import {typing_names}\n\n"
        f"{guarded_import}"
        f"type Key = {key_type}\n"
        f"{message.key_type}"
        f"type Language = Literal[\n{languages}]\n"
        f"type Category = Literal[\n{categories}]\n\n"
        f"SOURCE_LANGUAGE: Final[Language] = {source.language.value!r}\n"
        f"LANGUAGES: Final[tuple[Language, ...]] = (\n{languages})\n"
        "WORDS: Mapping[Language, Mapping[Key, str | Mapping[Category, str]]] = {\n"
        f"{''.join(map(_words, catalogs))}}}\n\n\n"
        f"{_plural_category(catalogs, rule_of)}{LOOKUP}{message.members}"
    )
