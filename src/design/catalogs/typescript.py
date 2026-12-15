"""The typed TypeScript module of a source catalog."""

import json
from typing import TYPE_CHECKING

from design.catalogs.catalog import (
    COUNT,
    Entry,
    Family,
    Marker,
    PluralCategory,
    gap_names,
    pieces_of,
    templates_of,
    word_gaps,
    word_markers,
    words_of,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from design.catalogs.catalog import LanguageTag, Piece, SourceCatalog, TranslationCatalog

    type Catalog = SourceCatalog | TranslationCatalog

# The module is laid out by this renderer; prettier would reflow its objects.
PRETTIER_IGNORE = "// prettier-ignore"
# The count is a number; the module formats it with `Intl.NumberFormat` of its own language.
NUMBER_FORMAT = "numberFormat"
# A family's function takes the count as its own argument, so the sentence is chosen by the number it shows.
PLURAL_RULES = "pluralRules"
TRANSLATED = "translated"
# A function taking fewer gaps than the source's still satisfies `Words`; this checks the other direction.
GAP_SET_CHECK = (
    f"// A translation that leaves out a gap of its source fails here.\n({{}}) as Words satisfies typeof {TRANSLATED};"
)


# A message is a marked-free key and the gaps of its word, so the wire type is derived from `Words`, which already types
# every key's gaps; a marked word is a list of parts, which no message carries.
MESSAGE_TYPES = """\
type MarkedKey = {
    [K in Key]: Words[K] extends readonly unknown[] | ((...values: never[]) => readonly unknown[]) ? K : never;
}[Key];
export type MessageKey = Exclude<Key, MarkedKey>;
type ValuesOf<K extends MessageKey> = Words[K] extends (count: number, gaps: infer G) => string
    ? G & { readonly count: number }
    : Words[K] extends (count: number) => string
      ? { readonly count: number }
      : Words[K] extends (gaps: infer G) => string
        ? G
        : Record<string, never>;
export type Message = { [K in MessageKey]: { readonly key: K; readonly values: ValuesOf<K> } }[MessageKey];
"""
# A plural family and a gap function both take one parameter, so only the generated family keys tell them apart. The
# message is read through a widened type so the loader compiles for a catalog without a message key, and the entry
# is called through a typed callable, as a `Function` call is an error under `no-unsafe-call`.
MESSAGE_RENDERER = """\
export const messageText = (words: Words, message: Message): string | undefined => {
    const { key, values }: { readonly key: string; readonly values: Readonly<Record<string, unknown>> } = message;
    if (!Object.hasOwn(words, key)) return undefined;
    const entry: unknown = (words as Readonly<Record<string, unknown>>)[key];
    if (typeof entry === "string") return entry;
    if (typeof entry !== "function") return undefined;
    const render = entry as (...values: readonly unknown[]) => unknown;
    const { count, ...gaps } = values;
    const sentence = families.has(key) ? render(count, gaps) : render(values);
    return typeof sentence === "string" ? sentence : undefined;
};
"""


def header(language: LanguageTag) -> str:
    return f"// Generated from the {language.value} catalog by design-catalogs. Do not edit."


def quoted(text: str) -> str:
    return json.dumps(text, ensure_ascii=False)


def module_specifier(language: LanguageTag) -> str:
    """The quoted specifier of a language's module: standard ESM needs `.js`, a bundler maps it to the `.ts` file."""
    return quoted(f"./{language.value}.js")


def reference(name: str, *, family: bool) -> str:
    if name != COUNT:
        return f"gaps.{name}"
    return f"{NUMBER_FORMAT}.format({COUNT if family else f'gaps.{COUNT}'})"


def expression(pieces: tuple[Piece, ...], *, family: bool = False) -> str:
    # Literal parts are JSON strings, so no catalog text can leave its string literal.
    return " + ".join(
        quoted(piece) if isinstance(piece, str) else reference(piece.name, family=family) for piece in pieces
    )


def gap_field(name: str) -> str:
    return f"readonly {name}: {'number' if name == COUNT else 'string'}"


def gap_parameter(names: Iterable[str]) -> str:
    return f"gaps: {{ {'; '.join(map(gap_field, names))} }}"


def family_parameters(family: Family) -> str:
    """The count, and the gaps beside it where the family has any: the count is no field of the gaps."""
    further = sorted(family.gaps - {COUNT})
    return f"{COUNT}: number, {gap_parameter(further)}" if further else f"{COUNT}: number"


def parts_type(markers: Iterable[str]) -> str:
    """The list of parts of a marked text: a string or a marked part of one of the text's marker names."""
    names = " | ".join(map(quoted, markers))
    return f"readonly (string | {{ readonly marker: {names}; readonly text: string }})[]"


def parts_expression(pieces: tuple[Piece, ...], *, family: bool = False) -> str:
    """The list of a marked text's parts: its plain runs as strings, each marked part as `{ marker, text }`."""
    runs: list[tuple[str | None, tuple[Piece, ...]]] = []
    name: str | None = None
    run: list[Piece] = []
    for piece in pieces:
        if not isinstance(piece, Marker):
            run.append(piece)
            continue
        if run:
            runs.append((name, tuple(run)))
        run = []
        name = None if piece.closing else piece.name
    if run:
        runs.append((name, tuple(run)))
    parts = (
        expression(found, family=family)
        if marker is None
        else f"{{ marker: {quoted(marker)}, text: {expression(found, family=family)} }}"
        for marker, found in runs
    )
    return f"[{', '.join(parts)}]"


def word_type(word: Entry | Family) -> str:
    markers = word_markers(word)
    result = parts_type(markers) if markers else "string"
    if isinstance(word, Family):
        return f"({family_parameters(word)}) => {result}"
    names = sorted(word_gaps(word))
    return f"({gap_parameter(names)}) => {result}" if names else result


def family_value(family: Family) -> str:
    """The function choosing the sentence of the category `Intl.PluralRules` gives the count.

    Every category has a row, so a category the family lacks falls back to its `other` sentence without a branch.
    A marked family returns the parts of the row, which `as const` keeps from widening the marker names.
    """
    marked = bool(family.markers)
    render_row = parts_expression if marked else expression
    rows = "".join(
        f"        {category}: {render_row(pieces_of(family.text_for(category)), family=True)},\n"
        for category in PluralCategory
    )
    result = f": {parts_type(family.markers)}" if marked else ""
    return (
        f"({family_parameters(family)}){result} => ({{\n{rows}    }}{' as const' if marked else ''})"
        f"[{PLURAL_RULES}.select({COUNT})]"
    )


def word_value(word: Entry | Family) -> str:
    if isinstance(word, Family):
        return family_value(word)
    pieces = pieces_of(word.text)
    markers = word_markers(word)
    if markers:
        parts = parts_expression(pieces)
        if gap_names(pieces):
            return f"({gap_parameter(sorted(gap_names(pieces)))}): {parts_type(markers)} => {parts}"
        return f"{parts} as {parts_type(markers)}"
    if gap_names(pieces):
        return f"({gap_parameter(sorted(gap_names(pieces)))}) => {expression(pieces)}"
    return quoted("".join(piece for piece in pieces if isinstance(piece, str)))


def word_lines(words: tuple[Entry | Family, ...]) -> str:
    return "".join(f"    {quoted(word.key.value)}: {word_value(word)},\n" for word in words)


def formats_count(word: Entry | Family) -> bool:
    return COUNT in word_gaps(word)


def helper_lines(language: LanguageTag, words: tuple[Entry | Family, ...]) -> str:
    """The number format and the plural rules of the module, each written once and only where a word uses it."""
    tag = quoted(language.value)
    number_format = f"const {NUMBER_FORMAT} = new Intl.NumberFormat({tag});\n"
    plural_rules = f"const {PLURAL_RULES} = new Intl.PluralRules({tag});\n"
    return (number_format if any(map(formats_count, words)) else "") + (
        plural_rules if any(isinstance(word, Family) for word in words) else ""
    )


def render(catalog: SourceCatalog) -> str:
    words = words_of(catalog.entries)
    type_lines = "".join(f"    readonly {quoted(word.key.value)}: {word_type(word)};\n" for word in words)
    return (
        f"{header(catalog.language)}\n\n"
        f"export const language = {quoted(catalog.language.value)};\n"
        f"{helper_lines(catalog.language, words)}"
        f"{PRETTIER_IGNORE}\n"
        f"export type Words = {{\n{type_lines}}};\n"
        f"{PRETTIER_IGNORE}\n"
        f"export const words: Words = {{\n{word_lines(words)}}};\n"
        "export type Key = keyof Words;\n"
    )


def words_declaration(words: tuple[Entry | Family, ...]) -> str:
    """The words typed as `Words`; where a word is a function or a list of parts, also checked for a gap or a marker
    it leaves out."""
    if any(isinstance(word, Family) or gap_names(pieces_of(word.text)) or word_markers(word) for word in words):
        return (
            f"const {TRANSLATED} = {{\n{word_lines(words)}}} satisfies Words;\n"
            f"{GAP_SET_CHECK}\n"
            f"export const words: Words = {TRANSLATED};\n"
        )
    return f"export const words: Words = {{\n{word_lines(words)}}};\n"


def render_translation(catalog: TranslationCatalog, source: LanguageTag) -> str:
    """The module of a translation, typed by the source module's `Words` so a wrong key set fails the type check."""
    words = words_of(catalog.entries)
    return (
        f"{header(catalog.language)}\n\n"
        f"import type {{ Words }} from {module_specifier(source)};\n"
        f"{helper_lines(catalog.language, words)}"
        f"{PRETTIER_IGNORE}\n"
        f"{words_declaration(words)}"
    )


def template_lines(key: str, template: str | dict[str, str]) -> str:
    if isinstance(template, str):
        return f"        {quoted(key)}: {quoted(template)},\n"
    sentences = "".join(f"            {quoted(category)}: {quoted(text)},\n" for category, text in template.items())
    return f"        {quoted(key)}: {{\n{sentences}        }},\n"


def render_templates(source: SourceCatalog, translations: Sequence[TranslationCatalog]) -> str:
    """The module of every language's catalog texts by key, the source first, the table the Python module holds as
    `WORDS`: a plural family is its sentences by category. Only tests import it."""
    catalogs: Sequence[Catalog] = (source, *translations)
    languages = "".join(
        f"    {quoted(catalog.language.value)}: {{\n"
        f"{''.join(template_lines(key, template) for key, template in templates_of(catalog.entries).items())}    }},\n"
        for catalog in catalogs
    )
    return (
        "// Generated from the catalogs by design-catalogs. Do not edit.\n\n"
        "export type Template = string | Readonly<Record<string, string>>;\n"
        f"{PRETTIER_IGNORE}\n"
        f"export const templates: Readonly<Record<string, Readonly<Record<string, Template>>>> = {{\n{languages}}};\n"
    )


def message_section(source: SourceCatalog) -> str:
    """The loader's type of the server's message and its renderer."""
    families = ", ".join(quoted(word.key.value) for word in words_of(source.entries) if isinstance(word, Family))
    return (
        f"{MESSAGE_TYPES}"
        f"{PRETTIER_IGNORE}\n"
        f"const families: ReadonlySet<string> = new Set([{families}]);\n"
        f"{MESSAGE_RENDERER}"
    )


def render_loader(source: SourceCatalog, translations: Sequence[LanguageTag], *, messages: bool) -> str:
    """The module naming the languages, the source first, loading the words of one on demand and, with `messages`,
    giving the type and the renderer of the server's message.

    A dynamic import gives each language its own chunk, so a person's page loads one language only.
    """
    languages = [source.language, *translations]
    imports = "".join(f"    {quoted(tag.value)}: () => import({module_specifier(tag)}),\n" for tag in languages)
    imported = "Key, Words" if messages else "Words"
    return (
        "// Generated from the catalogs by design-catalogs. Do not edit.\n\n"
        f"import type {{ {imported} }} from {module_specifier(source.language)};\n\n"
        f"export const languages = [{', '.join(quoted(tag.value) for tag in languages)}] as const;\n"
        "export type Language = (typeof languages)[number];\n"
        f"export const sourceLanguage: Language = {quoted(source.language.value)};\n"
        f"{PRETTIER_IGNORE}\n"
        "const modules: Record<Language, () => Promise<{ readonly words: Words }>> = {\n"
        f"{imports}}};\n"
        "export const loadWords = async (language: Language): Promise<Words> => (await modules[language]()).words;\n"
        f"{message_section(source) if messages else ''}"
    )
