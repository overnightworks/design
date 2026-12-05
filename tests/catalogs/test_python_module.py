import json
import subprocess
import sys
import typing
from pathlib import Path
from types import MappingProxyType

import pytest
from babel import Locale, localedata
from babel.plural import to_python

from design.catalogs.catalog import LanguageTag, SourceCatalog, TranslationCatalog
from design.catalogs.typescript import render as render_typescript
from design.catalogs.typescript import render_translation

REPOSITORY = Path(__file__).resolve().parents[2]


@pytest.fixture
def laid_out(module_text):
    """The module of a source and a translation, each with plain texts and one plural family."""
    return module_text(
        ("de", {"table_seatFree": "Frei", "table_seats_one": "{count} Platz", "table_seats_other": "{count} Plätze"}),
        (
            "pl",
            {"table_seatFree": "Wolne", "table_seats_one": "{count} miejsce", "table_seats_other": "{count} miejsc"},
        ),
    )


def test_render_writes_the_key_language_and_category_types_with_the_family_as_one_key(laid_out):
    assert laid_out.startswith(
        "# Generated from the catalogs by design-catalogs. Do not edit.\n"
        "# fmt: off\n"
        "from collections.abc import Mapping\n"
        "from string import Formatter\n"
        "from typing import Final, Literal, TypedDict, Unpack, cast, overload\n"
        "\n"
        "type Key = Literal[\n"
        "    'table.seatFree',\n"
        "    'table.seats',\n"
        "]\n"
        "type MessageKey = Literal[\n"
        "    'table.seatFree',\n"
        "    'table.seats',\n"
        "]\n"
        "type Language = Literal[\n"
        "    'de',\n"
        "    'pl',\n"
        "]\n"
        "type Category = Literal[\n"
        "    'zero',\n"
        "    'one',\n"
        "    'two',\n"
        "    'few',\n"
        "    'many',\n"
        "    'other',\n"
        "]\n"
        "\n"
        "SOURCE_LANGUAGE: Final[Language] = 'de'\n"
        "LANGUAGES: Final[tuple[Language, ...]] = (\n"
        "    'de',\n"
        "    'pl',\n"
        ")\n"
    )


def test_render_writes_the_words_of_every_language_one_entry_and_one_category_per_line(laid_out):
    assert (
        "WORDS: Mapping[Language, Mapping[Key, str | Mapping[Category, str]]] = {\n"
        "    'de': {\n"
        "        'table.seatFree': 'Frei',\n"
        "        'table.seats': {\n"
        "            'one': '{count} Platz',\n"
        "            'other': '{count} Plätze',\n"
        "        },\n"
        "    },\n"
        "    'pl': {\n"
        "        'table.seatFree': 'Wolne',\n"
        "        'table.seats': {\n"
        "            'one': '{count} miejsce',\n"
        "            'other': '{count} miejsc',\n"
        "        },\n"
        "    },\n"
        "}\n"
    ) in laid_out


def test_the_module_answers_every_language_and_key_by_text(module_text, load):
    module = load(
        module_text(
            ("de", {"table_seatFree": "Frei", "app_name": "Skat"}),
            ("pl", {"table_seatFree": "Wolne", "app_name": "Skat (pl)"}),
        )
    )

    assert module.SOURCE_LANGUAGE == "de"
    assert module.LANGUAGES == ("de", "pl")
    assert [module.text(language, "table.seatFree") for language in module.LANGUAGES] == ["Frei", "Wolne"]
    assert module.WORDS["pl"] == {"table.seatFree": "Wolne", "app.name": "Skat (pl)"}


def test_the_module_of_a_source_alone_holds_the_source_language_only(module_text, load):
    module = load(module_text(("de", {"table_seatFree": "Frei"})))

    assert module.LANGUAGES == ("de",)
    assert module.text("de", "table.seatFree") == "Frei"


def test_the_module_of_a_source_without_entries_imports_and_holds_no_text(module_text, load):
    module = load(module_text(("de", {})))

    assert module.WORDS == {"de": {}}


@pytest.mark.parametrize(
    "text",
    [
        'say "hi"',
        "it's",
        "both ' and \"",
        "back\\slash",
        "two\nlines",
        "ümlaut and 日本語",
        "line\u2028separator",
        "\x00 and \x1f",
        '"""',
        "'''",
        "%s and %(name)s",
        "'; raise SystemExit(1); '",
        "x" * 400,
    ],
)
def test_the_module_keeps_any_catalog_text_inside_its_literal(module_text, load, text):
    module = load(module_text(("de", {"table_text": text})))

    assert module.text("de", "table.text") == text
    assert list(module.WORDS["de"].values()) == [text]


def run_ruff(arguments, path):
    return subprocess.run(
        [sys.executable, "-m", "ruff", *arguments, "--config", str(REPOSITORY / "pyproject.toml"), str(path)],
        capture_output=True,
        text=True,
        check=False,
    )


SHORT_TEXTS = {"table_seatFree": "Frei", "app_text": 'say "hi" and it\'s'}
LONG_TEXTS = {**SHORT_TEXTS, "app_long": "long " * 80}
FAMILY_TEXTS = {**SHORT_TEXTS, "table_seats_one": "{count} Platz", "table_seats_other": "{count} Plätze"}
MESSAGE_TEXTS = {
    **FAMILY_TEXTS,
    "chat_greeting": "Hallo {id} {appName}",
    "takes_count": "{count} Takes",
    "e_f": "{class} und {count}",
    "home_note": "Nur {#strong}wichtig{/strong}",
}


@pytest.fixture
def write_module(module_text, tmp_path):
    def write(texts):
        path = tmp_path / "words.py"
        path.write_text(module_text(("de", texts), ("pl", texts)), encoding="utf-8")
        return path

    return write


@pytest.mark.parametrize(
    "texts",
    [SHORT_TEXTS, LONG_TEXTS, FAMILY_TEXTS, MESSAGE_TEXTS, {}],
    ids=["short", "long", "with a family", "with message gaps", "without entries"],
)
def test_ruff_format_leaves_the_module_unchanged_whatever_the_texts_and_their_length(write_module, texts):
    result = run_ruff(["format", "--check"], write_module(texts))

    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize(
    "texts",
    [SHORT_TEXTS, FAMILY_TEXTS, MESSAGE_TEXTS, {}],
    ids=["with texts", "with a family", "with message gaps", "without entries"],
)
def test_ruff_check_finds_nothing_in_the_module(write_module, texts):
    result = run_ruff(["check", "--no-cache"], write_module(texts))

    assert result.returncode == 0, result.stdout + result.stderr


SEATS = {"table_seats_one": "{count} Platz", "table_seats_other": "{count} Plätze"}
POLISH_SEATS = {
    "table_seats_one": "{count} miejsce",
    "table_seats_few": "{count} miejsca",
    "table_seats_many": "{count} miejsc",
    "table_seats_other": "{count} miejsca",
}


def test_text_fills_the_named_gaps_and_gives_doubled_braces_as_single_braces(module_text, load):
    module = load(module_text(("de", {"chat_greeting": "Hallo {name}, {{{place}}}"})))

    assert module.text("de", "chat.greeting", name="Eva", place="Ulm") == "Hallo Eva, {Ulm}"


def test_text_gives_doubled_braces_of_a_text_without_gaps_as_single_braces(module_text, load):
    module = load(module_text(("de", {"app_braces": "{{x}}"})))

    assert module.text("de", "app.braces") == "{x}"


def test_text_does_not_read_a_gap_value_as_a_gap(module_text, load):
    module = load(module_text(("de", {"chat_greeting": "Hallo {name}"})))

    assert module.text("de", "chat.greeting", name="{name}") == "Hallo {name}"


@pytest.mark.parametrize("gap", ["language", "key"])
def test_text_fills_a_gap_named_like_a_lookup_argument(module_text, load, gap):
    module = load(module_text(("de", {"app_label": f"Name: {{{gap}}}"})))

    assert module.text("de", "app.label", **{gap: "Deutsch"}) == "Name: Deutsch"


def test_text_formats_the_count_of_a_plain_text_that_has_a_count_gap(module_text, load):
    module = load(module_text(("de", {"chat_unread": "{count} ungelesen"})))

    assert module.text("de", "chat.unread", count=3) == "3 ungelesen"


@pytest.mark.parametrize(
    ("arguments", "named"),
    [
        pytest.param({}, "name", id="missing gap"),
        pytest.param({"name": "Eva", "place": "Ulm"}, "place", id="unknown gap"),
        pytest.param({"name": "Eva", "count": 3}, "count", id="count the text has no gap for"),
    ],
)
def test_text_raises_naming_the_key_and_the_gap_when_a_gap_is_missing_or_unknown(module_text, load, arguments, named):
    module = load(module_text(("de", {"chat_greeting": "Hallo {name}"})))

    with pytest.raises(TypeError, match=rf"chat\.greeting.*{named}"):
        module.text("de", "chat.greeting", **arguments)


def test_the_words_hold_a_family_under_its_family_key_and_not_its_categories_as_keys(module_text, load):
    module = load(module_text(("de", SEATS), ("pl", POLISH_SEATS)))

    assert module.WORDS["de"] == {"table.seats": {"one": "{count} Platz", "other": "{count} Plätze"}}
    assert module.WORDS["pl"]["table.seats"]["few"] == "{count} miejsca"


@pytest.mark.parametrize(
    ("language", "count", "expected"),
    [
        pytest.param("de", 0, "0 Plätze", id="zero in german"),
        pytest.param("de", 1, "1 Platz", id="one in german"),
        pytest.param("de", 2, "2 Plätze", id="two in german"),
        pytest.param("pl", 1, "1 miejsce", id="one in polish"),
        pytest.param("pl", 22, "22 miejsca", id="few in polish"),
        pytest.param("pl", 5, "5 miejsc", id="many in polish"),
        pytest.param("pl", 112, "112 miejsc", id="many in polish above a hundred"),
    ],
)
def test_text_of_a_family_chooses_the_sentence_of_the_category_of_the_count_and_fills_the_count(
    module_text, load, language, count, expected
):
    module = load(module_text(("de", SEATS), ("pl", POLISH_SEATS)))

    assert module.text(language, "table.seats", count=count) == expected


def test_text_of_a_family_falls_back_to_other_for_a_category_the_family_lacks(module_text, load):
    module = load(module_text(("de", SEATS), ("fr", SEATS)))

    assert module.text("fr", "table.seats", count=1_000_000) == "1000000 Plätze"


def test_text_of_a_family_returns_a_category_sentence_that_leaves_out_the_count_without_it(module_text, load):
    module = load(
        module_text(("de", {"table_seats_one": "Ein Platz frei", "table_seats_other": "{count} Plätze frei"}))
    )

    assert [module.text("de", "table.seats", count=count) for count in (1, 3)] == ["Ein Platz frei", "3 Plätze frei"]


def test_text_of_a_family_fills_the_gaps_beside_the_count(module_text, load):
    module = load(
        module_text(("de", {"table_seats_one": "{name}: {count} Platz", "table_seats_other": "{name}: {count} Plätze"}))
    )

    assert module.text("de", "table.seats", count=2, name="Eva") == "Eva: 2 Plätze"


@pytest.mark.parametrize(
    ("arguments", "named"),
    [
        pytest.param({}, "count", id="no count"),
        pytest.param({"count": 2, "name": "Eva"}, "name", id="unknown gap beside the count"),
    ],
)
def test_text_of_a_family_raises_naming_the_key_and_what_is_wrong_with_the_arguments(
    module_text, load, arguments, named
):
    module = load(module_text(("de", SEATS)))

    with pytest.raises(TypeError, match=rf"table\.seats.*{named}"):
        module.text("de", "table.seats", **arguments)


@pytest.mark.parametrize(
    ("language", "counts", "expected"),
    [
        pytest.param("de", (0, 1, 2, 11, 21), ["other", "one", "other", "other", "other"], id="german"),
        pytest.param(
            "pl", (0, 1, 2, 5, 12, 22, 112), ["many", "one", "few", "many", "many", "few", "many"], id="polish"
        ),
        pytest.param("fr", (0, 1, 2, 1_000_000), ["one", "one", "other", "many"], id="french"),
        pytest.param("ja", (0, 1, 2), ["other", "other", "other"], id="japanese without a plural"),
        pytest.param("tlh", (0, 1, 2), ["other", "other", "other"], id="a language babel has no rules for"),
    ],
)
def test_plural_category_gives_the_cldr_category_of_a_whole_count(module_text, load, language, counts, expected):
    module = load(module_text(("de", {"app_name": "x"}), (language, {"app_name": "x"})))

    assert [module.plural_category(language, count) for count in counts] == expected


def test_plural_category_takes_the_absolute_count(module_text, load):
    module = load(module_text(("de", {"app_name": "x"})))

    assert [module.plural_category("de", count) for count in (-1, -2)] == ["one", "other"]


def bcp47(identifier):
    """A Babel locale identifier as the language tag of a catalog: Babel writes variants in capitals."""
    return "-".join(part.lower() if len(part) > 4 and part.isupper() else part for part in identifier.split("_"))


def test_plural_category_equals_babels_rule_for_every_locale_babel_ships_over_zero_to_two_hundred(module_text, load):
    """LANG-11."""
    identifiers = {bcp47(identifier): identifier for identifier in localedata.locale_identifiers()}
    languages = [(tag, {"app_name": "x"}) for tag in identifiers if tag != "de"]
    module = load(module_text(("de", {"app_name": "x"}), *languages))

    differing = []
    for tag, identifier in identifiers.items():
        babel = to_python(Locale.parse(identifier).plural_form)
        differing.extend((tag, count) for count in range(201) if module.plural_category(tag, count) != babel(count))

    assert differing == []


def test_plural_category_of_a_module_of_a_language_without_a_plural_rule_needs_no_count(module_text, load):
    text = module_text(("ja", {"app_name": "x"}))

    assert "abs(count)" not in text
    assert load(text).plural_category("ja", 1) == "other"


def test_python_and_typescript_modules_of_the_same_catalogs_choose_and_fill_the_same_sentences(
    catalog, module_text, load, evaluate
):
    """LANG-14."""
    source = ("de", {"table_seats_one": "Ein Platz frei", "table_seats_other": "{count} Plätze frei"})
    translations = [("en", SEATS), ("pl", POLISH_SEATS)]
    counts = [0, 1, 2, 3, 5, 11, 12, 21, 22, 100, 101, 112, 999]
    modules = {
        "de.ts": render_typescript(catalog(SourceCatalog, *source)),
        **{
            f"{language}.ts": render_translation(catalog(TranslationCatalog, language, texts), LanguageTag("de"))
            for language, texts in translations
        },
    }
    probe = (
        f"const counts = {counts}; const result = {{}};"
        + "".join(
            f'{{ const {{ words }} = await import("./{language}.ts");'
            f' result.{language} = counts.map((count) => words["table.seats"](count)); }}'
            for language in ("de", "en", "pl")
        )
        + "process.stdout.write(JSON.stringify(result));"
    )
    python = load(module_text(source, *translations))

    assert evaluate(modules, probe) == {
        language: [python.text(language, "table.seats", count=count) for count in counts]
        for language in ("de", "en", "pl")
    }


def test_text_returns_a_marked_sentence_without_its_markers(module_text, load):
    """LANG-25."""
    text = "Archive {#strong}{count} takes{/strong} and permanently delete {#strong}{deleted}{/strong}. Not undone."
    module = load(module_text(("de", {"retention_archiveConfirm": text, "home_note": "Nur {#strong}wichtig{/strong}"})))

    assert module.text("de", "home.note") == "Nur wichtig"
    assert module.text("de", "retention.archiveConfirm", count=3, deleted="2") == (
        "Archive 3 takes and permanently delete 2. Not undone."
    )


def test_text_returns_the_marked_sentence_of_a_family_without_its_markers(module_text, load):
    module = load(
        module_text(
            (
                "de",
                {"table_seats_one": "{#b}{count}{/b} Platz {{x}}", "table_seats_other": "{#b}{count}{/b} Plätze {{x}}"},
            )
        )
    )

    assert [module.text("de", "table.seats", count=count) for count in (1, 2)] == ["1 Platz {x}", "2 Plätze {x}"]


def test_the_words_of_a_marked_text_hold_the_sentence_without_its_markers(module_text, load):
    module = load(module_text(("de", {"home_note": "Nur {#strong}wichtig{/strong}"})))

    assert module.WORDS["de"] == {"home.note": "Nur wichtig"}


@pytest.mark.parametrize(
    ("arguments", "sentence"),
    [
        pytest.param(
            ("fr", "table.seatFree"), r"unknown language 'fr'; the languages are \['de', 'pl'\]", id="language"
        ),
        pytest.param(("de", "table.nope"), r"unknown key 'table\.nope'", id="key"),
        pytest.param(
            ("pl", "table.seats.one"),
            r"unknown key 'table\.seats\.one'; a plural family is named by its family key 'table\.seats'",
            id="category of a family",
        ),
        pytest.param(
            ("de", "table.seatFree.other"), r"unknown key 'table\.seatFree\.other'\"$", id="suffix of a plain key"
        ),
    ],
)
def test_text_raises_saying_whether_the_language_or_the_key_is_unknown(laid_out, load, arguments, sentence):
    module = load(laid_out)

    with pytest.raises(KeyError, match=sentence):
        module.text(*arguments, count=1)


@pytest.fixture
def message_module(module_text, load, every_kind):
    return load(module_text(*every_kind))


@pytest.fixture(params=["message", "message_of"])
def construct(request, message_module):
    """The constructor of a token as `construct(key, **values)`: `message`, and `message_of` with the values as a
    mapping."""
    if request.param == "message":
        return message_module.message
    return lambda key, **values: message_module.message_of(key, values)


@pytest.mark.parametrize(
    ("key", "values", "token"),
    [
        pytest.param("app.name", {}, {"key": "app.name", "values": {}}, id="plain"),
        pytest.param("chat.greeting", {"name": "Eva"}, {"key": "chat.greeting", "values": {"name": "Eva"}}, id="gap"),
        pytest.param("takes.count", {"count": 3}, {"key": "takes.count", "values": {"count": 3}}, id="plain count"),
        pytest.param(
            "table.seats",
            {"count": 3, "name": "Eva"},
            {"key": "table.seats", "values": {"count": 3, "name": "Eva"}},
            id="family",
        ),
        pytest.param("songs.left", {"count": 5}, {"key": "songs.left", "values": {"count": 5}}, id="family count only"),
    ],
)
def test_message_gives_the_token_of_each_kind_and_json_keeps_it_with_the_count_a_number(construct, key, values, token):
    """LANG-26."""
    written = construct(key, **values)

    assert written == token
    assert json.dumps(written) == json.dumps(token)


@pytest.mark.parametrize(
    ("key", "values", "error", "named"),
    [
        pytest.param("app.nope", {}, KeyError, "unknown key 'app.nope'", id="unknown key"),
        pytest.param("home.note", {}, TypeError, "marked", id="marked key"),
        pytest.param("chat.greeting", {}, TypeError, "missing the gaps", id="missing gap"),
        pytest.param("chat.greeting", {"name": "Eva", "more": "x"}, TypeError, "has no gaps", id="unknown gap"),
        pytest.param("chat.greeting", {"name": 3}, TypeError, "name", id="gap as a number"),
        pytest.param("takes.count", {"count": "3"}, TypeError, "count", id="count as text"),
        pytest.param("takes.count", {"count": True}, TypeError, "count", id="count as true"),
        pytest.param("table.seats", {"name": "Eva"}, TypeError, "pass count", id="family without its count"),
    ],
)
def test_message_refuses_a_key_or_values_that_misfit(construct, key, values, error, named):
    """LANG-26."""
    with pytest.raises(error, match=named):
        construct(key, **values)


@pytest.mark.parametrize(
    ("key", "values"),
    [pytest.param(3, {}, id="key as a number"), pytest.param("chat.greeting", None, id="values as none")],
)
def test_message_of_refuses_a_key_or_values_that_are_no_key_and_mapping(message_module, key, values):
    """LANG-26."""
    with pytest.raises(TypeError, match="key and its values"):
        message_module.message_of(key, values)


@pytest.mark.parametrize(
    "values",
    [
        pytest.param({1: "x"}, id="lone gap name that is no string"),
        pytest.param({1: "x", "a": "y"}, id="mixed gap names"),
    ],
)
def test_message_of_refuses_a_gap_name_that_is_no_string_by_name(message_module, values):
    """LANG-26."""
    with pytest.raises(TypeError, match="gap name 1 is no string"):
        message_module.message_of("chat.greeting", values)


def test_message_of_takes_a_key_known_at_run_time_and_any_mapping_of_values(message_module):
    """LANG-26."""
    key = "table." + "seats"

    assert message_module.message_of(key, MappingProxyType({"count": 2, "name": "Eva"})) == {
        "key": "table.seats",
        "values": {"count": 2, "name": "Eva"},
    }


@pytest.mark.parametrize(
    ("texts", "key", "values", "named"),
    [
        pytest.param(
            {"chat_greeting": "Hallo {name}"},
            "chat.greeting",
            {"name": "Eva", "more": "x"},
            "has no gaps",
            id="unknown gap",
        ),
        pytest.param({"chat_greeting": "Hallo {name}"}, "chat.greeting", {}, "missing the gaps", id="missing gap"),
        pytest.param(
            {"table_seats_one": "{count}", "table_seats_other": "{count}"},
            "table.seats",
            {},
            "pass count",
            id="family without its count",
        ),
    ],
)
def test_message_refuses_the_same_when_every_key_of_the_catalog_has_the_same_gaps(
    module_text, load, texts, key, values, named
):
    """LANG-26."""
    module = load(module_text(("de", texts)))

    with pytest.raises(TypeError, match=named):
        module.message(key, **values)


@pytest.mark.parametrize(
    "texts",
    [
        pytest.param({"paramField_defaultMissing": "Default missing for {key}", "app_name": "x"}, id="many signatures"),
        pytest.param({"paramField_defaultMissing": "Default missing for {key}"}, id="one signature"),
    ],
)
def test_message_takes_a_gap_named_like_its_key_parameter(module_text, load, texts):
    module = load(module_text(("de", texts)))

    assert module.message("paramField.defaultMissing", key="tempo") == {
        "key": "paramField.defaultMissing",
        "values": {"key": "tempo"},
    }


def test_message_of_builds_and_message_text_renders_the_message_of_a_key_whose_gap_is_a_python_keyword(
    module_text, load
):
    module = load(module_text(("de", {"e_f": "{class} und {count}"})))

    assert module.message_of("e.f", {"class": "x", "count": 1}) == {"key": "e.f", "values": {"class": "x", "count": 1}}
    assert module.message_text("de", module.message_of("e.f", {"class": "x", "count": 1})) == "x und 1"


@pytest.mark.parametrize("language", ["de", "en", "pl"])
def test_message_text_gives_the_sentence_of_each_kind_in_the_given_language(message_module, written_messages, language):
    """LANG-27."""
    tokens, sentences = written_messages

    assert [message_module.message_text(language, token) for token in tokens] == sentences[language]


@pytest.mark.parametrize(
    ("language", "token", "sentence"),
    [
        pytest.param("de", '{"key": "chat.greeting", "values": {"name": "Eva"}}', "Hallo Eva", id="stored row"),
        pytest.param(
            "pl", '{"key": "chat.greeting", "values": {"name": "Eva"}}', "Cześć Eva", id="stored row in polish"
        ),
        pytest.param("de", '{"key": "home.note", "values": {}}', "Nur wichtig", id="stored marked key"),
    ],
)
def test_message_text_gives_the_sentence_of_a_stored_row_and_without_the_markers_of_a_marked_key(
    message_module, language, token, sentence
):
    """LANG-27."""
    assert message_module.message_text(language, json.loads(token)) == sentence


@pytest.mark.parametrize(
    ("token", "error", "named"),
    [
        pytest.param({"key": "app.gone", "values": {}}, KeyError, "unknown key 'app.gone'", id="key the catalog lacks"),
        pytest.param({"key": "chat.greeting", "values": {}}, TypeError, "missing the gaps", id="missing gap"),
        pytest.param(
            {"key": "chat.greeting", "values": {"name": "Eva", "x": "y"}}, TypeError, "has no gaps", id="unknown gap"
        ),
        pytest.param({"key": "chat.greeting", "values": {"name": 3}}, TypeError, "name", id="gap as a number"),
        pytest.param({"key": "takes.count", "values": {"count": "3"}}, TypeError, "count", id="count as text"),
        pytest.param({"key": "takes.count", "values": {"count": True}}, TypeError, "count", id="count as true"),
        pytest.param(
            {"key": "takes.count", "values": {"count": 3.0}}, TypeError, "count", id="count as a fraction-free float"
        ),
        pytest.param(
            {"key": "table.seats", "values": {"name": "Eva"}}, TypeError, "pass count", id="family without count"
        ),
        pytest.param(
            {"key": "chat.greeting", "values": {1: "a", "name": "Eva"}},
            TypeError,
            "the gap name 1 is no string",
            id="mixed gap names",
        ),
        pytest.param({"key": 3, "values": {}}, TypeError, "key and its values", id="key as a number"),
        pytest.param({"key": "chat.greeting", "values": None}, TypeError, "key and its values", id="values as none"),
        pytest.param({"key": "chat.greeting"}, TypeError, "key and its values", id="row without values"),
        pytest.param({"values": {}}, TypeError, "key and its values", id="row without key"),
        pytest.param([1], TypeError, "key and its values", id="row as a list"),
        pytest.param(None, TypeError, "key and its values", id="row as none"),
    ],
)
def test_message_text_raises_for_a_row_that_misfits_its_key(message_module, token, error, named):
    """LANG-27."""
    with pytest.raises(error, match=named):
        message_module.message_text("de", token)


def test_message_annotations_resolve_at_run_time_for_frameworks_that_read_them(message_module):
    hints = typing.get_type_hints(message_module.Message)

    assert list(hints) == ["key", "values"]


def test_a_message_python_writes_renders_in_typescript_as_python_renders_it(
    message_module, run_loader, messages_probe, every_kind
):
    """LANG-26 and LANG-27."""
    counts = [0, 1, 2, 3, 5, 11, 12, 21, 22, 100, 101, 112, 999]
    tokens = [
        *(message_module.message("table.seats", count=count, name="Eva") for count in counts),
        *(message_module.message("songs.left", count=count) for count in counts),
        *(message_module.message("takes.count", count=count) for count in counts),
        message_module.message("app.name"),
        message_module.message_of("chat.greeting", {"name": "Eva"}),
        json.loads('{"key": "chat.greeting", "values": {"name": "Eva"}}'),
    ]
    probe = messages_probe(tokens)

    assert run_loader(probe, *every_kind) == {
        language: [message_module.message_text(language, token) for token in tokens] for language in ("de", "en", "pl")
    }
