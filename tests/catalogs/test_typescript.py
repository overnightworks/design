import re
from typing import TYPE_CHECKING

import pytest

from design.catalogs.catalog import Entry, Key, LanguageTag, SourceCatalog, TranslationCatalog
from design.catalogs.typescript import render, render_loader, render_templates, render_translation

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from support.builders import (
        CatalogBuilder,
        EveryKind,
        MessagesProbe,
        MessageToken,
        ModuleTextBuilder,
        RunLoader,
        SourceCatalogBuilder,
        TranslationFamilyCatalog,
        WordsModule,
    )

type Evaluate = Callable[[dict[str, str], str], object]


def test_render_writes_the_language_the_written_out_type_the_words_and_the_key_type(
    source_catalog: SourceCatalogBuilder,
) -> None:
    module = render(source_catalog(table_seatFree="Frei", app_name="Skat"))

    assert module == (
        "// Generated from the de catalog by design-catalogs. Do not edit.\n"
        "\n"
        'export const language = "de";\n'
        "// prettier-ignore\n"
        "export type Words = {\n"
        '    readonly "table.seatFree": string;\n'
        '    readonly "app.name": string;\n'
        "};\n"
        "// prettier-ignore\n"
        "export const words: Words = {\n"
        '    "table.seatFree": "Frei",\n'
        '    "app.name": "Skat",\n'
        "};\n"
        "export type Key = keyof Words;\n"
    )


def test_render_translation_imports_the_words_type_of_the_source_and_declares_the_words_with_it() -> None:
    catalog = TranslationCatalog(
        language=LanguageTag("pl"),
        entries=(Entry(Key("table.seatFree"), "Wolne"), Entry(Key("app.name"), 'Skat "pl"')),
    )

    assert render_translation(catalog, LanguageTag("de")) == (
        "// Generated from the pl catalog by design-catalogs. Do not edit.\n"
        "\n"
        'import type { Words } from "./de.js";\n'
        "// prettier-ignore\n"
        "export const words: Words = {\n"
        '    "table.seatFree": "Wolne",\n'
        '    "app.name": "Skat \\"pl\\"",\n'
        "};\n"
    )


def test_render_gives_the_same_bytes_for_the_same_catalog(source_catalog: SourceCatalogBuilder) -> None:
    first = render(source_catalog(table_seatFree="Frei"))
    second = render(source_catalog(table_seatFree="Frei"))

    assert first == second


def test_render_keeps_umlauts_readable(source_catalog: SourceCatalogBuilder) -> None:
    assert "lässt" in render(source_catalog(table_loadFailed="Der Tisch lässt sich nicht laden"))


@pytest.mark.parametrize(
    "text",
    [
        'say "hi"',
        "back\\slash",
        "two\nlines",
        'break"; process.exit(1); "',
        "</script><script>alert(1)</script>",
        "line\u2028separator",
    ],
)
def test_render_keeps_any_catalog_text_inside_its_literal(
    evaluate: Evaluate, source_catalog: SourceCatalogBuilder, text: str
) -> None:
    probe = 'import { words } from "./de.ts"; process.stdout.write(JSON.stringify(words));'

    assert evaluate({"de.ts": render(source_catalog(table_text=text))}, probe) == {"table.text": text}


@pytest.fixture
def greeting() -> str:
    """A text with a plain and a `count` gap."""
    return "Hallo {name}, du hast {count} Nachrichten"


@pytest.fixture
def call_greeting() -> Callable[[str], str]:
    """The probe that prints what the greeting of a module returns for Eva and 1234567."""

    def build(module: str) -> str:
        return (
            f'import {{ words }} from "./{module}.ts";'
            ' process.stdout.write(JSON.stringify(words["chat.greeting"]({ name: "Eva", count: 1234567 })));'
        )

    return build


def test_render_writes_a_text_with_gaps_as_a_function_of_its_gaps_in_the_type_and_the_words(
    source_catalog: SourceCatalogBuilder, greeting: str
) -> None:
    module = render(source_catalog(chat_greeting=greeting, app_name="Skat"))

    assert module == (
        "// Generated from the de catalog by design-catalogs. Do not edit.\n"
        "\n"
        'export const language = "de";\n'
        'const numberFormat = new Intl.NumberFormat("de");\n'
        "// prettier-ignore\n"
        "export type Words = {\n"
        '    readonly "chat.greeting": (gaps: { readonly count: number; readonly name: string }) => string;\n'
        '    readonly "app.name": string;\n'
        "};\n"
        "// prettier-ignore\n"
        "export const words: Words = {\n"
        '    "chat.greeting": (gaps: { readonly count: number; readonly name: string }) =>'
        ' "Hallo " + gaps.name + ", du hast " + numberFormat.format(gaps.count) + " Nachrichten",\n'
        '    "app.name": "Skat",\n'
        "};\n"
        "export type Key = keyof Words;\n"
    )


def test_a_gap_function_fills_its_gaps_and_formats_count_with_the_language_of_the_module(
    evaluate: Evaluate, source_catalog: SourceCatalogBuilder, greeting: str, call_greeting: Callable[[str], str]
) -> None:
    """LANG-11."""
    value = evaluate({"de.ts": render(source_catalog(chat_greeting=greeting))}, call_greeting("de"))

    assert value == "Hallo Eva, du hast 1.234.567 Nachrichten"


def test_a_translations_gap_function_formats_count_with_its_own_language(
    evaluate: Evaluate, call_greeting: Callable[[str], str]
) -> None:
    translation = TranslationCatalog(
        language=LanguageTag("en"), entries=(Entry(Key("chat.greeting"), "{name} has {count} messages"),)
    )

    value = evaluate({"en.ts": render_translation(translation, LanguageTag("de"))}, call_greeting("en"))

    assert value == "Eva has 1,234,567 messages"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param("Nutze {{Klammern}} bei {name}", "Nutze {Klammern} bei Eva", id="doubled braces beside a gap"),
        pytest.param('"; process.exit(1); "{name}', '"; process.exit(1); "Eva', id="a literal that tries to leave"),
        pytest.param("{name}{name}", "EvaEva", id="a gap used twice"),
        pytest.param("`${{process.exit(1)}}` {name}", "`${process.exit(1)}` Eva", id="a template literal"),
    ],
)
def test_a_gap_function_keeps_every_literal_inside_its_string_and_unescapes_doubled_braces(
    evaluate: Evaluate, source_catalog: SourceCatalogBuilder, text: str, expected: str
) -> None:
    probe = (
        'import { words } from "./de.ts"; process.stdout.write(JSON.stringify(words["chat.text"]({ name: "Eva" })));'
    )

    assert evaluate({"de.ts": render(source_catalog(chat_text=text))}, probe) == expected


def test_a_text_without_gaps_but_with_doubled_braces_is_a_string_with_single_braces(
    evaluate: Evaluate, source_catalog: SourceCatalogBuilder
) -> None:
    probe = 'import { words } from "./de.ts"; process.stdout.write(JSON.stringify(words["chat.text"]));'

    assert evaluate({"de.ts": render(source_catalog(chat_text="Nutze {{Klammern}}"))}, probe) == "Nutze {Klammern}"


@pytest.fixture
def translation_family_catalog(catalog: CatalogBuilder) -> TranslationFamilyCatalog:
    """A translation catalog holding one plural family `table.seats`, by category."""

    def build(language: str, **texts: str) -> TranslationCatalog:
        return catalog(
            TranslationCatalog, language, {f"table_seats_{category}": text for category, text in texts.items()}
        )

    return build


def sentences(*categories: str) -> dict[str, str]:
    """One sentence per category that names the category and the count, so a result says which one was chosen."""
    return {category: f"{category} {{count}}" for category in categories}


def call_seats(counts: Iterable[int | float], module: str = "de") -> str:
    """The probe that prints what the seats family of a module returns for each count."""
    return (
        f'import {{ words }} from "./{module}.ts";'
        f' process.stdout.write(JSON.stringify({list(counts)}.map((count) => words["table.seats"](count))));'
    )


def test_render_writes_a_family_as_one_function_of_the_count_choosing_by_one_hoisted_plural_rules(
    source_catalog: SourceCatalogBuilder,
) -> None:
    module = render(
        source_catalog(table_seats_one="{count} Platz", table_seats_other="{count} Plätze", app_name="Skat")
    )

    assert module == (
        "// Generated from the de catalog by design-catalogs. Do not edit.\n"
        "\n"
        'export const language = "de";\n'
        'const numberFormat = new Intl.NumberFormat("de");\n'
        'const pluralRules = new Intl.PluralRules("de");\n'
        "// prettier-ignore\n"
        "export type Words = {\n"
        '    readonly "table.seats": (count: number) => string;\n'
        '    readonly "app.name": string;\n'
        "};\n"
        "// prettier-ignore\n"
        "export const words: Words = {\n"
        '    "table.seats": (count: number) => ({\n'
        '        zero: numberFormat.format(count) + " Plätze",\n'
        '        one: numberFormat.format(count) + " Platz",\n'
        '        two: numberFormat.format(count) + " Plätze",\n'
        '        few: numberFormat.format(count) + " Plätze",\n'
        '        many: numberFormat.format(count) + " Plätze",\n'
        '        other: numberFormat.format(count) + " Plätze",\n'
        "    })[pluralRules.select(count)],\n"
        '    "app.name": "Skat",\n'
        "};\n"
        "export type Key = keyof Words;\n"
    )


@pytest.mark.parametrize(
    ("language", "categories", "counts", "expected"),
    [
        pytest.param("de", ("one", "other"), (0, 1, 2), ["other 0", "one 1", "other 2"], id="de"),
        pytest.param(
            "pl",
            ("one", "few", "many", "other"),
            (0, 1, 2, 5, 22, 1.5),
            ["many 0", "one 1", "few 2", "many 5", "few 22", "other 1,5"],
            id="pl",
        ),
    ],
)
def test_a_family_function_chooses_the_sentence_of_the_category_its_language_gives_the_count(
    evaluate: Evaluate,
    language: str,
    categories: tuple[str, ...],
    counts: tuple[int | float, ...],
    expected: list[str],
    translation_family_catalog: TranslationFamilyCatalog,
) -> None:
    """LANG-11."""
    catalog = translation_family_catalog(language, **sentences(*categories))
    module = render_translation(catalog, LanguageTag("de"))

    assert evaluate({f"{language}.ts": module}, call_seats(counts, language)) == expected


@pytest.mark.parametrize(
    ("language", "texts", "counts", "expected"),
    [
        pytest.param(
            "fr", {"one": "eins", "other": "viele"}, (1, 1000000), ["eins", "viele"], id="other for a missing category"
        ),
        pytest.param(
            "de",
            {"one": "Ein Platz frei", "other": "{count} Plätze frei"},
            (1, 3),
            ["Ein Platz frei", "3 Plätze frei"],
            id="a category sentence that leaves out the count",
        ),
    ],
)
def test_a_family_function_returns_the_sentence_of_the_category_it_chooses(
    evaluate: Evaluate,
    translation_family_catalog: TranslationFamilyCatalog,
    language: str,
    texts: dict[str, str],
    counts: tuple[int, ...],
    expected: list[str],
) -> None:
    module = render_translation(translation_family_catalog(language, **texts), LanguageTag("de"))

    assert evaluate({f"{language}.ts": module}, call_seats(counts, language)) == expected


def test_a_family_function_fills_the_gaps_beside_the_count(
    evaluate: Evaluate, translation_family_catalog: TranslationFamilyCatalog
) -> None:
    module = render_translation(
        translation_family_catalog("en", one="{name} has {count} seat", other="{name} has {count} seats"),
        LanguageTag("de"),
    )
    probe = (
        'import { words } from "./en.ts";'
        ' process.stdout.write(JSON.stringify(words["table.seats"](1234, { name: "Eva" })));'
    )

    assert evaluate({"en.ts": module}, probe) == "Eva has 1,234 seats"


def test_a_family_and_a_plain_text_of_a_translation_are_two_keys_of_its_words(
    evaluate: Evaluate, translation_family_catalog: TranslationFamilyCatalog
) -> None:
    catalog = TranslationCatalog(
        language=LanguageTag("pl"),
        entries=(
            *translation_family_catalog("pl", **sentences("one", "few", "many", "other")).entries,
            Entry(Key("app.name"), "Skat"),
        ),
    )
    probe = (
        'import { words } from "./pl.ts";'
        ' process.stdout.write(JSON.stringify([Object.keys(words), words["app.name"]]));'
    )

    assert evaluate({"pl.ts": render_translation(catalog, LanguageTag("de"))}, probe) == [
        ["table.seats", "app.name"],
        "Skat",
    ]


def test_render_loader_lists_the_languages_source_first_and_loads_each_module_by_a_dynamic_import(
    source_catalog: SourceCatalogBuilder,
) -> None:
    """LANG-14."""
    loader = render_loader(source_catalog(app_name="Skat"), (LanguageTag("pl"), LanguageTag("pt-BR")), messages=False)

    assert loader == (
        "// Generated from the catalogs by design-catalogs. Do not edit.\n"
        "\n"
        'import type { Words } from "./de.js";\n'
        "\n"
        'export const languages = ["de", "pl", "pt-BR"] as const;\n'
        "export type Language = (typeof languages)[number];\n"
        'export const sourceLanguage: Language = "de";\n'
        "// prettier-ignore\n"
        "const modules: Record<Language, () => Promise<{ readonly words: Words }>> = {\n"
        '    "de": () => import("./de.js"),\n'
        '    "pl": () => import("./pl.js"),\n'
        '    "pt-BR": () => import("./pt-BR.js"),\n'
        "};\n"
        "export const loadWords = async (language: Language): Promise<Words> => (await modules[language]()).words;\n"
    )


def test_render_loader_lists_the_source_alone_when_there_is_no_translation(
    source_catalog: SourceCatalogBuilder,
) -> None:
    assert 'export const languages = ["de"] as const;\n' in render_loader(
        source_catalog(app_name="Skat"), (), messages=False
    )


@pytest.mark.parametrize(
    ("texts", "families"),
    [
        pytest.param({"app_name": "Skat"}, "[]", id="no family"),
        pytest.param(
            {"table_seats_one": "{count}", "table_seats_other": "{count}", "songs_left_other": "{count}"},
            '["table.seats", "songs.left"]',
            id="two families",
        ),
    ],
)
def test_render_loader_writes_the_message_type_the_family_keys_and_the_renderer(
    source_catalog: SourceCatalogBuilder, texts: dict[str, str], families: str
) -> None:
    loader = render_loader(source_catalog(**texts), (), messages=True)

    assert 'import type { Key, Words } from "./de.js";\n' in loader
    assert f"const families: ReadonlySet<string> = new Set({families});\n" in loader
    assert "export type Message = " in loader
    assert "export const messageText = " in loader


@pytest.mark.parametrize("name", ["Message", "MessageKey", "MarkedKey", "messageText", "families", "Key"])
def test_render_loader_without_the_message_section_writes_none_of_its_members(
    source_catalog: SourceCatalogBuilder, name: str
) -> None:
    loader = render_loader(
        source_catalog(table_seats_one="{count}", table_seats_other="{count}", app_name="Skat"), (), messages=False
    )

    assert not re.search(rf"\b{name}\b", loader)


def test_load_words_resolves_to_the_words_of_the_language(run_loader: RunLoader) -> None:
    probe = (
        "const loaded = await Promise.all(loader.languages.map((language) => loader.loadWords(language)));"
        "process.stdout.write(JSON.stringify(loaded));"
    )

    assert run_loader(probe) == [{"table.seatFree": "Frei"}, {"table.seatFree": "Wolne"}]


def test_the_loader_names_the_languages_and_the_source_language(run_loader: RunLoader) -> None:
    probe = "process.stdout.write(JSON.stringify([loader.languages, loader.sourceLanguage]));"

    assert run_loader(probe) == [["de", "pl"], "de"]


def test_message_text_renders_each_kind_in_the_language_of_the_words_and_a_lacked_or_marked_key_as_undefined(
    run_loader: RunLoader,
    messages_probe: MessagesProbe,
    every_kind: EveryKind,
    written_messages: tuple[list[MessageToken], dict[str, list[str]]],
) -> None:
    """LANG-27."""
    tokens, sentences = written_messages
    probe = messages_probe(
        tokens,
        "const german = await loader.loadWords('de');"
        'const gone = { key: "app.gone", values: {} };'
        "result.gone = loader.messageText(german, gone) ?? null;"
        'const marked = { key: "home.note", values: {} };'
        "result.marked = loader.messageText(german, marked) ?? null;"
        'const markedGap = { key: "home.confirm", values: { name: "Eva" } };'
        "result.markedGap = loader.messageText(german, markedGap) ?? null;",
    )
    catalogs = [(language, {**texts, "home_confirm": "{#strong}{name}{/strong}"}) for language, texts in every_kind]

    assert run_loader(probe, *catalogs) == {**sentences, "gone": None, "marked": None, "markedGap": None}


PARTS = 'readonly (string | { readonly marker: "strong"; readonly text: string })[]'


def test_render_writes_a_marked_text_with_gaps_as_a_function_returning_parts_with_an_explicit_type(
    source_catalog: SourceCatalogBuilder,
) -> None:
    """LANG-25."""
    module = render(source_catalog(home_confirm="Lösche {#strong}{count} Takes{/strong} von {name}"))

    gaps = "gaps: { readonly count: number; readonly name: string }"
    assert f'    readonly "home.confirm": ({gaps}) => {PARTS};\n' in module
    assert (
        f'    "home.confirm": ({gaps}): {PARTS} =>'
        ' ["Lösche ", { marker: "strong", text: numberFormat.format(gaps.count) + " Takes" }, " von " + gaps.name],\n'
    ) in module


def evaluated(evaluate: Evaluate, source_catalog: SourceCatalogBuilder, call: str, **texts: str) -> object:
    """What the call (an expression over `words`) returns for a de module of the texts."""
    probe = f'import {{ words }} from "./de.ts"; process.stdout.write(JSON.stringify({call}));'
    return evaluate({"de.ts": render(source_catalog(**texts))}, probe)


@pytest.mark.parametrize(
    ("text", "parts"),
    [
        pytest.param(
            "{#strong}Wichtig{/strong} nur", [{"marker": "strong", "text": "Wichtig"}, " nur"], id="at the start"
        ),
        pytest.param(
            "{#a}x{/a}{#b}y{/b}",
            [{"marker": "a", "text": "x"}, {"marker": "b", "text": "y"}],
            id="adjacent parts with no empty string between",
        ),
        pytest.param(
            "Use {{braces}} {#a}{{x}}{/a} too",
            ["Use {braces} ", {"marker": "a", "text": "{x}"}, " too"],
            id="doubled braces merge into the literal around them",
        ),
    ],
)
def test_a_marked_text_without_gaps_evaluates_to_its_parts(
    evaluate: Evaluate, source_catalog: SourceCatalogBuilder, text: str, parts: list[str | dict[str, str]]
) -> None:
    assert evaluated(evaluate, source_catalog, 'words["home.note"]', home_note=text) == parts


@pytest.mark.parametrize(
    "literal", ['say "hi"', "back\\slash", "two\nlines", '"; process.exit(1); "', "</script>", "line\u2028separator"]
)
def test_a_marked_text_keeps_every_literal_inside_its_string(
    evaluate: Evaluate, source_catalog: SourceCatalogBuilder, literal: str
) -> None:
    escaped = literal.replace("{", "{{").replace("}", "}}")

    assert evaluated(evaluate, source_catalog, 'words["home.note"]', home_note=f"{escaped} {{#a}}{escaped}{{/a}}") == [
        f"{literal} ",
        {"marker": "a", "text": literal},
    ]


def test_a_marked_text_with_gaps_evaluates_to_its_parts_with_the_gaps_filled(
    evaluate: Evaluate, source_catalog: SourceCatalogBuilder
) -> None:
    text = "Archive {#strong}{count} takes{/strong} and delete {#strong}{deleted}{/strong}. {name}"
    call = 'words["home.note"]({ count: 1234, deleted: "2", name: "Eva" })'

    assert evaluated(evaluate, source_catalog, call, home_note=text) == [
        "Archive ",
        {"marker": "strong", "text": "1.234 takes"},
        " and delete ",
        {"marker": "strong", "text": "2"},
        ". Eva",
    ]


def test_a_gap_alone_outside_a_part_is_a_string_part(evaluate: Evaluate, source_catalog: SourceCatalogBuilder) -> None:
    call = 'words["home.note"]({ name: "Eva" })'

    assert evaluated(evaluate, source_catalog, call, home_note="{name}{#a}x{/a}") == [
        "Eva",
        {"marker": "a", "text": "x"},
    ]


def test_a_marked_family_evaluates_to_the_parts_of_the_category_of_the_count(
    evaluate: Evaluate, source_catalog: SourceCatalogBuilder
) -> None:
    call = '[1, 2].map((count) => words["table.seats"](count, { name: "Eva" }))'

    assert evaluated(
        evaluate,
        source_catalog,
        call,
        table_seats_one="{name}: {#strong}{count}{/strong} Platz",
        table_seats_other="{name}: {#strong}{count}{/strong} Plätze",
    ) == [
        ["Eva: ", {"marker": "strong", "text": "1"}, " Platz"],
        ["Eva: ", {"marker": "strong", "text": "2"}, " Plätze"],
    ]


def test_the_templates_module_holds_the_table_the_python_module_holds_as_words(
    evaluate: Evaluate,
    catalog: CatalogBuilder,
    module_text: ModuleTextBuilder,
    load: Callable[[str], WordsModule],
    every_kind: EveryKind,
) -> None:
    """LANG-28."""
    source, *translations = every_kind
    templates = render_templates(
        catalog(SourceCatalog, *source), tuple(catalog(TranslationCatalog, *each) for each in translations)
    )
    probe = 'const { templates } = await import("./templates.ts"); process.stdout.write(JSON.stringify(templates));'

    assert evaluate({"templates.ts": templates}, probe) == load(module_text(*every_kind)).WORDS
