"""The Python module of every catalog: the keys and languages as types, the words, the plural rules and the lookup."""

import keyword
from typing import TYPE_CHECKING

from design.catalogs.catalog import (
    COUNT,
    Entry,
    Family,
    PluralCategory,
    without_markers,
    word_gaps,
    word_markers,
    words_of,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Sequence

    from design.catalogs.catalog import LanguageTag, PluralRule, SourceCatalog, TranslationCatalog

    type Catalog = SourceCatalog | TranslationCatalog

HEADER = "# Generated from the catalogs by design-catalogs. Do not edit."
# `ruff format` rewrites `repr`'s single quotes and folds a one-element subscript onto one line despite its
# trailing comma, so the module keeps the layout this renderer gives it.
KEEP_LAYOUT = "# fmt: off"
# The lookup fills the gaps with `str.format`, which reads `{{` and `}}` as the catalog does. The count is written
# as plain digits: the grouping and digits of `Intl.NumberFormat` need the CLDR data of the language at run time.
# `language` and `key` are positional-only, so a gap may carry either name.
LOOKUP = """\


def _sentence(language: Language, key: Key, values: Mapping[str, str | int], /) -> str:
    if language not in WORDS:
        raise KeyError(f'unknown language {language!r}; the languages are {list(WORDS)}')
    if key not in WORDS[language]:
        family = key.rpartition('.')[0]
        is_family = any(name == family and not isinstance(entry, str) for name, entry in WORDS[language].items())
        hint = f'; a plural family is named by its family key {family!r}' if is_family else ''
        raise KeyError(f'unknown key {key!r}{hint}')
    words = WORDS[language][key]
    count = values.get('count')
    if isinstance(words, str):
        sentence, counted = words, False
    elif not isinstance(count, int):
        raise TypeError(f'{key!r} is a plural family: pass count')
    else:
        sentence, counted = words.get(plural_category(language, count), words['other']), True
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
        if name == 'count':
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f'{key!r}: the gap {name!r} takes a number, not {value!r}')
        elif not isinstance(value, str):
            raise TypeError(f'{key!r}: the gap {name!r} takes a string, not {value!r}')
"""
MESSAGE_FUNCTIONS = """\


def _check_shape(key: object, values: object, shown: str, /) -> None:
    if not isinstance(key, str) or not isinstance(values, Mapping):
        raise TypeError(f'a message is a key and its values, not {shown}')


def message_of(key: MessageKey, values: Mapping[str, str | int], /) -> Message:
    _check_shape(key, values, f'{key!r} and {values!r}')
    if key in _MARKED_KEYS:
        raise TypeError(f'{key!r} has a marked part, which a message does not carry')
    _check_values(key, values)
    _sentence(SOURCE_LANGUAGE, key, values)
    return {'key': key, 'values': dict(values)}


def _check_message(message: object, /) -> None:
    shown = repr(message)
    row: Mapping[object, object] = cast('Mapping[object, object]', message) if isinstance(message, Mapping) else {}
    _check_shape(row.get('key'), row.get('values'), shown)


def message_text(language: Language, message: Message, /) -> str:
    _check_message(message)
    _check_values(message['key'], message['values'])
    return _sentence(language, message['key'], message['values'])
"""


def _lines(items: Iterable[str], indent: int = 1) -> str:
    return "".join(f"{'    ' * indent}{item},\n" for item in items)


def _word(word: Entry | Family) -> str:
    if isinstance(word, Entry):
        return f"{word.key.value!r}: {without_markers(word.text)!r}"
    sentences = _lines(
        (f"{category.value!r}: {without_markers(text)!r}" for category, text in word.texts.items()), indent=3
    )
    return f"{word.key.value!r}: {{\n{sentences}        }}"


def _words(catalog: Catalog) -> str:
    entries = _lines(map(_word, words_of(catalog.entries)), indent=2)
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
    return word_gaps(word) | ({COUNT} if isinstance(word, Family) else frozenset())


def _field_type(name: str) -> str:
    return "int" if name == COUNT else "str"


def _values_type(ordinal: int, names: frozenset[str]) -> str:
    """The values a message of one gap set takes, as the TypedDict the overload unpacks.

    A gap named after a Python keyword is no class field, so its set takes the functional form.
    """
    name = f"_Values{ordinal}"
    fields = sorted(names)
    if any(map(keyword.iskeyword, fields)):
        items = ", ".join(f"{field!r}: {_field_type(field)}" for field in fields)
        return f"{name} = TypedDict({name!r}, {{{items}}})\n"
    return f"class {name}(TypedDict):\n" + "".join(f"    {field}: {_field_type(field)}\n" for field in fields)


def _overload(keys: Iterable[str], values: str | None) -> str:
    """The signature of `message` for some keys; their gaps are the values type, none where there is no gap."""
    unpacked = f"    **values: Unpack[{values}],\n" if values else ""
    literals = _lines(map(repr, keys), indent=2)
    return f"def message(\n    key: Literal[\n{literals}    ],\n    /,\n{unpacked}) -> Message: ..."


def _constructor(groups: dict[frozenset[str], list[str]], values: dict[frozenset[str], str]) -> str:
    """`message`: one overload for each gap set, or for the keys without gaps, and an implementation forwarding to
    `message_of`.

    A catalog of one gap set has one signature; `@overload` needs two, so a second one accepts no key. A catalog
    whose keys have no gaps needs no overload.
    """
    if not values:
        return "def message(key: MessageKey, /) -> Message:\n    return message_of(key, {})\n"
    overloads = [f"@overload\n{_overload(keys, values.get(names))}\n" for names, keys in groups.items()]
    if len(groups) == 1:
        overloads.append("@overload\ndef message(key: Never, /) -> Message: ...\n")
    implementation = (
        "def message(key: MessageKey, /, **values: str | int) -> Message:\n    return message_of(key, values)\n"
    )
    return "".join((*overloads, implementation))


def _split_marked(words: tuple[Entry | Family, ...]) -> tuple[list[Entry | Family], list[Entry | Family]]:
    """The words a message may name, and the marked ones it refuses (a marked text is no message)."""
    message_words = [word for word in words if not word_markers(word)]
    marked_words = [word for word in words if word_markers(word)]
    return message_words, marked_words


def _message_section(message_words: list[Entry | Family], marked_words: list[Entry | Family]) -> tuple[str, set[str]]:
    """The members of the module that build, check and render the server's message, and the `typing` names they
    use; none for a catalog without a message key."""
    if not message_words:
        return "", set()
    groups: dict[frozenset[str], list[str]] = {}
    for word in message_words:
        groups.setdefault(_signature(word), []).append(word.key.value)
    values = {names: f"_Values{ordinal}" for ordinal, names in enumerate(filter(None, groups), start=1)}
    marked = _lines(repr(word.key.value) for word in marked_words)
    marked_keys = f"frozenset({{\n{marked}}})" if marked else "frozenset()"
    types = "".join(f"\n\n{_values_type(ordinal, names)}" for ordinal, names in enumerate(values, start=1))
    section = (
        f"\n\n_MARKED_KEYS: Final[frozenset[str]] = {marked_keys}\n\n\n"
        "class Message(TypedDict):\n"
        '    """The token of a text for a person: a catalog key and its values."""\n\n'
        "    key: MessageKey\n"
        "    values: dict[str, str | int]\n"
        f"{CHECK_VALUES}{types}\n\n{_constructor(groups, values)}{MESSAGE_FUNCTIONS}"
    )
    names = {"TypedDict", "cast"}
    if values:
        names |= {"Unpack", "overload"}
    if len(groups) == 1 and values:
        names.add("Never")
    return section, names


def render(
    source: SourceCatalog, translations: Sequence[TranslationCatalog], rule_of: Callable[[LanguageTag], PluralRule]
) -> str:
    """The module of the source and its translations, in this order, every text `repr`-quoted and
    without its markers.

    A plural family is one key; `rule_of` gives the plural rule of a language, which the module holds as code.
    """
    catalogs = (source, *translations)
    words = words_of(source.entries)
    languages = _lines(repr(catalog.language.value) for catalog in catalogs)
    keys = tuple(word.key.value for word in words)
    key_type = f"Literal[\n{_lines(map(repr, keys))}]" if keys else "Never"
    categories = _lines(repr(category.value) for category in PluralCategory)
    message_words, marked_words = _split_marked(words)
    messages, message_names = _message_section(message_words, marked_words)
    message_keys = [word.key.value for word in message_words]
    message_type = f"type MessageKey = Literal[\n{_lines(map(repr, message_keys))}]\n" if message_keys else ""
    imported = {
        *(() if message_keys else ("TYPE_CHECKING",)),
        "Final",
        "Literal",
        *message_names,
        *(() if keys else ("Never",)),
    }
    typing_names = ", ".join(sorted(imported, key=lambda name: (not name.isupper(), name[0].islower(), name)))
    # `Final` on WORDS would narrow its type to the literal below, and a catalog without a plural family or without a
    # gap then makes a branch of `text` unnecessary for a strict type checker.
    # `message_of` tests its values against `Mapping` at run time; every other use is an annotation.
    mapping_import = "from collections.abc import Mapping\n" if message_keys else ""
    type_checking_import = "" if message_keys else "if TYPE_CHECKING:\n    from collections.abc import Mapping\n\n"
    return (
        f"{HEADER}\n{KEEP_LAYOUT}\n"
        f"{mapping_import}"
        "from string import Formatter\n"
        f"from typing import {typing_names}\n\n"
        f"{type_checking_import}"
        f"type Key = {key_type}\n"
        f"{message_type}"
        f"type Language = Literal[\n{languages}]\n"
        f"type Category = Literal[\n{categories}]\n\n"
        f"SOURCE_LANGUAGE: Final[Language] = {source.language.value!r}\n"
        f"LANGUAGES: Final[tuple[Language, ...]] = (\n{languages})\n"
        "WORDS: Mapping[Language, Mapping[Key, str | Mapping[Category, str]]] = {\n"
        f"{''.join(map(_words, catalogs))}}}\n\n\n"
        f"{_plural_category(catalogs, rule_of)}{LOOKUP}{messages}"
    )
