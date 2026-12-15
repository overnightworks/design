import json
import re
import subprocess
import textwrap
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from design.catalogs.catalog import LanguageTag, SourceCatalog, TranslationCatalog
from design.catalogs.typescript import render, render_loader, render_templates, render_translation

if TYPE_CHECKING:
    from collections.abc import Callable

    from support.builders import CatalogBuilder, EveryKind, MessageToken, RenderTexts, SourceCatalogBuilder

REPOSITORY = Path(__file__).resolve().parent.parent.parent


@pytest.fixture
def keys_catalog(source_catalog: SourceCatalogBuilder) -> SourceCatalog:
    return source_catalog(table_seatFree="Frei", app_name="Skat")


@pytest.fixture
def target_of(catalog: CatalogBuilder) -> RenderTexts:
    """The Polish module that holds the given keys, each with one text."""

    def build(*keys: str) -> str:
        return render_translation(
            catalog(TranslationCatalog, "pl", {key.replace(".", "_"): "Tekst" for key in keys}), LanguageTag("de")
        )

    return build


def type_check(
    directory: Path,
    probe: str,
    target: str = "",
    *,
    catalog: SourceCatalog,
    messages: bool = True,
    templates: str | None = None,
) -> subprocess.CompletedProcess[str]:
    if templates is not None:
        (directory / "templates.ts").write_text(templates, encoding="utf-8")
    (directory / "de.ts").write_text(render(catalog), encoding="utf-8")
    (directory / "pl.ts").write_text(target, encoding="utf-8")
    (directory / "index.ts").write_text(
        render_loader(catalog, (LanguageTag("pl"),), messages=messages), encoding="utf-8"
    )
    (directory / "consumer.ts").write_text(probe, encoding="utf-8")
    return subprocess.run(
        [
            "pnpm",
            "exec",
            "tsc",
            "--noEmit",
            "--strict",
            "--ignoreConfig",
            "--target",
            "ES2022",
            "--module",
            "ESNext",
            "--moduleResolution",
            "bundler",
            "--skipLibCheck",
            str(directory / "consumer.ts"),
        ],
        cwd=REPOSITORY,
        capture_output=True,
        text=True,
        check=False,
    )


def test_a_consumer_using_catalog_keys_passes_tsc_strict(tmp_path: Path, keys_catalog: SourceCatalog) -> None:
    probe = (
        'import { words, type Key } from "./de";\n'
        'const key: Key = "table.seatFree";\n'
        'export const text: string = words[key] + words["app.name"];\n'
    )

    result = type_check(tmp_path, probe, catalog=keys_catalog)

    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(
    "probe",
    [
        pytest.param('import type { Key } from "./de";\nexport const key: Key = "table.nope";\n', id="key type"),
        pytest.param('import { words } from "./de";\nexport const text = words["table.nope"];\n', id="lookup"),
    ],
)
def test_a_consumer_using_a_wrong_key_fails_tsc_strict(tmp_path: Path, probe: str, keys_catalog: SourceCatalog) -> None:
    """LANG-1."""
    result = type_check(tmp_path, probe, catalog=keys_catalog)

    assert result.returncode != 0
    assert "table.nope" in result.stdout


TARGET_CONSUMER = 'import { words } from "./pl";\nexport const text: string = words["table.seatFree"];\n'


def test_a_target_module_with_every_key_of_the_source_passes_tsc_strict(
    tmp_path: Path, keys_catalog: SourceCatalog, target_of: RenderTexts
) -> None:
    target = target_of("table.seatFree", "app.name")

    result = type_check(tmp_path, TARGET_CONSUMER, target, catalog=keys_catalog)

    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(
    ("keys", "named"),
    [
        pytest.param(("table.seatFree",), "app.name", id="missing key"),
        pytest.param(("table.seatFree", "app.name", "table.nope"), "table.nope", id="extra key"),
    ],
)
def test_a_target_module_whose_keys_differ_from_the_sources_fails_tsc_strict(
    tmp_path: Path, keys: tuple[str, ...], named: str, keys_catalog: SourceCatalog, target_of: RenderTexts
) -> None:
    """LANG-14."""
    target = target_of(*keys)

    result = type_check(tmp_path, TARGET_CONSUMER, target, catalog=keys_catalog)

    assert result.returncode != 0
    assert "pl.ts" in result.stdout
    assert named in result.stdout


@pytest.fixture
def gap_catalog(source_catalog: SourceCatalogBuilder) -> SourceCatalog:
    return source_catalog(chat_greeting="Hallo {name}, du hast {count} Nachrichten")


@pytest.fixture
def target_greeting() -> str:
    return greet_from("pl", '{ name: "Eva", count: 3 }')


@pytest.fixture
def gap_translation(catalog: CatalogBuilder) -> Callable[[str], str]:
    def build(text: str) -> str:
        return render_translation(catalog(TranslationCatalog, "pl", {"chat_greeting": text}), LanguageTag("de"))

    return build


def greet_from(module: str, gaps: str) -> str:
    return f'import {{ words }} from "./{module}";\nexport const text: string = words["chat.greeting"]({gaps});\n'


def greet(gaps: str) -> str:
    return greet_from("de", gaps)


def test_a_consumer_passing_every_gap_of_a_text_passes_tsc_strict(tmp_path: Path, gap_catalog: SourceCatalog) -> None:
    result = type_check(tmp_path, greet('{ name: "Eva", count: 3 }'), catalog=gap_catalog)

    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(
    ("gaps", "named"),
    [
        pytest.param('{ name: "Eva" }', "count", id="missing gap"),
        pytest.param('{ name: "Eva", count: 3, other: "x" }', "other", id="extra gap"),
        pytest.param(
            "{ name: 1, count: 3 }", "'number' is not assignable to type 'string'", id="wrong type of a plain gap"
        ),
        pytest.param(
            '{ name: "Eva", count: "3" }',
            "'string' is not assignable to type 'number'",
            id="wrong type of the count gap",
        ),
    ],
)
def test_a_consumer_passing_the_wrong_gaps_fails_tsc_strict(
    tmp_path: Path, gaps: str, named: str, gap_catalog: SourceCatalog
) -> None:
    result = type_check(tmp_path, greet(gaps), catalog=gap_catalog)

    assert result.returncode != 0
    assert "consumer.ts" in result.stdout
    assert named in result.stdout


def test_a_target_module_with_the_gaps_of_the_source_passes_tsc_strict(
    tmp_path: Path, gap_catalog: SourceCatalog, target_greeting: str, gap_translation: Callable[[str], str]
) -> None:
    target = gap_translation("{count} wiadomosci dla {name}")

    result = type_check(tmp_path, target_greeting, target, catalog=gap_catalog)

    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(
    ("text", "named"),
    [
        pytest.param("{count} wiadomosci dla {name} {other}", "other", id="gap the source lacks"),
        pytest.param("wiadomosci dla {name}", "count", id="dropped gap of the source"),
    ],
)
def test_a_target_module_whose_gaps_differ_from_the_sources_fails_tsc_strict(
    tmp_path: Path,
    gap_catalog: SourceCatalog,
    target_greeting: str,
    gap_translation: Callable[[str], str],
    text: str,
    named: str,
) -> None:
    result = type_check(tmp_path, target_greeting, gap_translation(text), catalog=gap_catalog)

    assert result.returncode != 0
    assert "pl.ts" in result.stdout
    assert named in result.stdout


@pytest.mark.parametrize("module", [pytest.param("de", id="source"), pytest.param("pl", id="target")])
def test_a_consumer_assigning_to_the_words_of_a_module_fails_tsc_strict(
    tmp_path: Path, module: str, keys_catalog: SourceCatalog, target_of: RenderTexts
) -> None:
    target = target_of("table.seatFree", "app.name")
    probe = f'import {{ words }} from "./{module}";\nwords["app.name"] = "replacement";\n'

    result = type_check(tmp_path, probe, target, catalog=keys_catalog)

    assert result.returncode != 0
    assert "consumer.ts" in result.stdout
    assert "read-only" in result.stdout


@pytest.fixture
def family_catalog(source_catalog: SourceCatalogBuilder) -> SourceCatalog:
    return source_catalog(table_seats_one="{name} hat {count} Platz", table_seats_other="{name} hat {count} Plätze")


def seats(arguments: str, module: str = "de") -> str:
    return f'import {{ words }} from "./{module}";\nexport const text: string = words["table.seats"]({arguments});\n'


def test_a_consumer_passing_the_count_and_the_gaps_of_a_family_passes_tsc_strict(
    tmp_path: Path, family_catalog: SourceCatalog
) -> None:
    result = type_check(tmp_path, seats('3, { name: "Eva" }'), catalog=family_catalog)

    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(
    ("arguments", "named"),
    [
        pytest.param("", "Expected 2 arguments, but got 0", id="missing count"),
        pytest.param('{ name: "Eva" }', "Expected 2 arguments, but got 1", id="gaps without a count"),
        pytest.param(
            '"3", { name: "Eva" }',
            "Argument of type 'string' is not assignable to parameter of type 'number'",
            id="count as a string",
        ),
        pytest.param("3", "Expected 2 arguments, but got 1", id="missing gaps"),
        pytest.param("3, {}", "'name' is missing", id="missing gap"),
        pytest.param('3, { name: "Eva", count: 3 }', "'count' does not exist", id="a second count in the gaps"),
    ],
)
def test_a_consumer_passing_the_wrong_arguments_to_a_family_fails_tsc_strict(
    tmp_path: Path, family_catalog: SourceCatalog, arguments: str, named: str
) -> None:
    result = type_check(tmp_path, seats(arguments), catalog=family_catalog)

    assert result.returncode != 0
    assert "consumer.ts" in result.stdout
    assert named in result.stdout


def test_a_consumer_passing_gaps_to_a_family_without_further_gaps_fails_tsc_strict(
    tmp_path: Path, source_catalog: SourceCatalogBuilder
) -> None:
    catalog = source_catalog(table_seats_one="{count} Platz", table_seats_other="{count} Plätze")

    result = type_check(tmp_path, seats("3, {}"), catalog=catalog)

    assert result.returncode != 0
    assert "Expected 1 arguments, but got 2" in result.stdout


@pytest.fixture
def family_translation(catalog: CatalogBuilder) -> RenderTexts:
    """The Polish module of the seats family, one text per category in the order one, few, many, other."""
    categories = ("one", "few", "many", "other")

    def build(*texts: str) -> str:
        entries = {f"table_seats_{category}": text for category, text in zip(categories, texts, strict=True)}
        return render_translation(catalog(TranslationCatalog, "pl", entries), LanguageTag("de"))

    return build


def test_a_target_module_with_the_family_in_the_categories_of_its_language_passes_tsc_strict(
    tmp_path: Path, family_catalog: SourceCatalog, family_translation: RenderTexts
) -> None:
    target = family_translation(*("{name}: {count}",) * 4)

    result = type_check(tmp_path, seats('3, { name: "Eva" }', "pl"), target, catalog=family_catalog)

    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(
    ("texts", "named"),
    [
        pytest.param(("{count}",) * 4, "name", id="dropped gap of the source"),
        pytest.param(("{name}: {count} {other}",) * 4, "other", id="gap the source lacks"),
    ],
)
def test_a_target_module_whose_family_gaps_differ_from_the_sources_fails_tsc_strict(
    tmp_path: Path, family_catalog: SourceCatalog, family_translation: RenderTexts, texts: tuple[str, ...], named: str
) -> None:
    result = type_check(tmp_path, seats('3, { name: "Eva" }', "pl"), family_translation(*texts), catalog=family_catalog)

    assert result.returncode != 0
    assert "pl.ts" in result.stdout
    assert named in result.stdout


def test_a_target_module_without_the_family_fails_tsc_strict(
    tmp_path: Path, source_catalog: SourceCatalogBuilder, target_of: RenderTexts
) -> None:
    catalog = source_catalog(
        table_seats_one="{name} hat {count} Platz", table_seats_other="{name} hat {count} Plätze", app_name="Skat"
    )
    target = target_of("app.name")

    result = type_check(tmp_path, seats('3, { name: "Eva" }', "pl"), target, catalog=catalog)

    assert result.returncode != 0
    assert "pl.ts" in result.stdout
    assert "table.seats" in result.stdout


def test_a_consumer_reading_the_page_language_and_loading_its_words_passes_tsc_strict(
    tmp_path: Path, keys_catalog: SourceCatalog, target_of: RenderTexts
) -> None:
    """LANG-14."""
    probe = (
        'import { languages, loadWords, sourceLanguage } from "./index";\n'
        "const tag = document.documentElement.lang;\n"
        "const language = languages.find((candidate) => candidate === tag) ?? sourceLanguage;\n"
        'export const seatFree: string = (await loadWords(language))["table.seatFree"];\n'
    )
    target = target_of("table.seatFree", "app.name")

    result = type_check(tmp_path, probe, target, catalog=keys_catalog)

    assert result.returncode == 0, result.stdout


def test_a_consumer_loading_a_language_no_catalog_has_fails_tsc_strict(
    tmp_path: Path, keys_catalog: SourceCatalog
) -> None:
    probe = 'import { loadWords } from "./index";\nexport const words = loadWords("fr");\n'

    result = type_check(tmp_path, probe, catalog=keys_catalog)

    assert result.returncode != 0
    assert '"fr"' in result.stdout


def marked(first: str | None, second: str | None, *, gaps: bool) -> str:
    """A sentence of two parts named `first` and `second`; a name of None leaves that part as plain words."""

    def part(name: str | None, content: str) -> str:
        return content if name is None else f"{{#{name}}}{content}{{/{name}}}"

    return f"{part(first, '{count}' if gaps else 'A')} z {part(second, '{name}' if gaps else 'B')}"


MARKED_SHAPES = {
    "plain": ({"home_note": marked("strong", "code", gaps=False)}, ("home_note",)),
    "gaps": ({"home_note": marked("strong", "code", gaps=True)}, ("home_note",)),
    "family": (
        {
            "home_note_one": marked("strong", "code", gaps=True),
            "home_note_other": marked("strong", "code", gaps=True),
        },
        ("home_note_one", "home_note_few", "home_note_many", "home_note_other"),
    ),
}
CALLS = {
    "plain": 'words["home.note"]',
    "gaps": 'words["home.note"]({ count: 3, name: "Eva" })',
    "family": 'words["home.note"](3, { name: "Eva" })',
}
READ_PARTS = (
    'import { words } from "./MODULE";\n'
    "export const text: string ="
    " CALL.map((part) => (typeof part === 'string' ? part : part.marker + part.text)).join('');\n"
)


def marked_check(
    directory: Path, catalog: CatalogBuilder, shape: str, consumer: str, target: str | None = None
) -> subprocess.CompletedProcess[str]:
    """Type checks the consumer (CALL stands for the shape's call) against the de module of the shape and, given
    the text of a Polish translation, its module."""
    texts, keys = MARKED_SHAPES[shape]
    module = ""
    if target is not None:
        translated = catalog(TranslationCatalog, "pl", dict.fromkeys(keys, target))
        module = render_translation(translated, LanguageTag("de"))
    source = catalog(SourceCatalog, "de", texts)
    return type_check(directory, consumer.replace("CALL", CALLS[shape]), module, catalog=source)


@pytest.mark.parametrize("shape", MARKED_SHAPES)
def test_a_consumer_reading_the_parts_of_a_marked_text_passes_tsc_strict(
    tmp_path: Path, catalog: CatalogBuilder, shape: str
) -> None:
    result = marked_check(tmp_path, catalog, shape, READ_PARTS.replace("MODULE", "de"))

    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize("shape", MARKED_SHAPES)
@pytest.mark.parametrize(
    ("statement", "named"),
    [
        pytest.param("CALL.push('x');", "push", id="changing the list"),
        pytest.param(
            "export const same = CALL.some((part) => typeof part !== 'string' && part.marker === 'em');",
            "no overlap",
            id="a marker the text lacks",
        ),
        pytest.param("export const text: string = CALL;", "not assignable to type 'string'", id="a list as a string"),
    ],
)
def test_a_consumer_misusing_the_parts_of_a_marked_text_fails_tsc_strict(
    tmp_path: Path, catalog: CatalogBuilder, shape: str, statement: str, named: str
) -> None:
    probe = f'import {{ words }} from "./de";\n{statement}\n'

    result = marked_check(tmp_path, catalog, shape, probe)

    assert result.returncode != 0
    assert "consumer.ts" in result.stdout
    assert named in result.stdout


@pytest.mark.parametrize("shape", MARKED_SHAPES)
def test_a_target_module_with_the_markers_of_the_source_passes_tsc_strict_in_both_directions(
    tmp_path: Path, catalog: CatalogBuilder, shape: str
) -> None:
    target = marked("code", "strong", gaps=shape != "plain")

    result = marked_check(tmp_path, catalog, shape, READ_PARTS.replace("MODULE", "pl"), target)

    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize("shape", MARKED_SHAPES)
@pytest.mark.parametrize(
    ("names", "named"),
    [
        pytest.param(("strong", "em"), "em", id="a marker the source lacks"),
        pytest.param(("strong", None), "code", id="a marker of the source left out"),
    ],
)
def test_a_target_module_whose_markers_differ_from_the_sources_fails_tsc_strict(
    tmp_path: Path, catalog: CatalogBuilder, shape: str, names: tuple[str | None, str | None], named: str
) -> None:
    target = marked(*names, gaps=shape != "plain")

    result = marked_check(tmp_path, catalog, shape, READ_PARTS.replace("MODULE", "pl"), target)

    assert result.returncode != 0
    assert "pl.ts" in result.stdout
    assert named in result.stdout


def documented_block(language: str) -> str:
    """The one fenced block of `language` in the languages standard, without its indentation."""
    document = (REPOSITORY / "docs" / "languages.md").read_text(encoding="utf-8")
    (block,) = re.findall(rf"^ *```{language}\n(.*?)^ *```$", document, flags=re.DOTALL | re.MULTILINE)
    return textwrap.dedent(block)


@pytest.fixture
def documented_catalog(source_catalog: SourceCatalogBuilder) -> SourceCatalog:
    """The source catalog of the documented marked text."""
    text = re.search(r'^msgid "(.*)"$', documented_block("po"), flags=re.MULTILINE)
    assert text
    return source_catalog(retention_archiveConfirm=text[1])


def svelte_check(directory: Path, page: str, catalog: SourceCatalog) -> subprocess.CompletedProcess[str]:
    """Type checks the module of the documented marked text's catalog and the page against each other."""
    (directory / "de.ts").write_text(render(catalog), encoding="utf-8")
    (directory / "Page.svelte").write_text(page, encoding="utf-8")
    (directory / "tsconfig.json").write_text(
        json.dumps(
            {
                "compilerOptions": {
                    "strict": True,
                    "target": "ES2022",
                    "module": "ESNext",
                    "moduleResolution": "bundler",
                    "noEmit": True,
                    "skipLibCheck": True,
                    "verbatimModuleSyntax": True,
                },
                "include": ["*.ts", "*.svelte"],
            }
        ),
        encoding="utf-8",
    )
    return subprocess.run(
        [
            *("pnpm", "exec", "svelte-check", "--workspace", str(directory)),
            *("--tsconfig", str(directory / "tsconfig.json"), "--threshold", "error"),
        ],
        cwd=REPOSITORY,
        capture_output=True,
        text=True,
        check=False,
    )


def test_the_page_of_the_languages_standard_renders_the_parts_of_a_marked_text_under_svelte_check(
    tmp_path: Path, documented_catalog: SourceCatalog
) -> None:
    page = documented_block("svelte")

    result = svelte_check(tmp_path, page, documented_catalog)

    assert result.returncode == 0, result.stdout
    assert "{@html" not in page


def test_a_page_choosing_the_element_of_a_marker_the_text_lacks_fails_svelte_check(
    tmp_path: Path, documented_catalog: SourceCatalog
) -> None:
    page = documented_block("svelte").replace('"help"', '"terms"')

    result = svelte_check(tmp_path, page, documented_catalog)

    assert result.returncode != 0
    assert "Page.svelte" in result.stdout
    assert "no overlap" in result.stdout


@pytest.fixture
def every_kind_catalog(catalog: CatalogBuilder, every_kind: EveryKind) -> SourceCatalog:
    return catalog(SourceCatalog, *every_kind[0])


@pytest.fixture
def polish(catalog: CatalogBuilder, every_kind: EveryKind) -> str:
    """The Polish module of the every-kind catalog."""
    return render_translation(catalog(TranslationCatalog, *every_kind[2]), LanguageTag("de"))


def message_probe(literal: str) -> str:
    return f'import type {{ Message }} from "./index";\nexport const message: Message = {literal};\n'


def test_the_tokens_python_writes_for_each_kind_pass_tsc_strict_as_a_message(
    tmp_path: Path,
    every_kind_catalog: SourceCatalog,
    polish: str,
    written_messages: tuple[list[MessageToken], dict[str, list[str]]],
) -> None:
    """LANG-26."""
    tokens, _ = written_messages
    stored = '{ "key": "chat.greeting", "values": { "name": "Eva" } }'
    probe = (
        'import type { Message } from "./index";\n'
        f"export const messages: readonly Message[] = [{', '.join(json.dumps(token) for token in tokens)}, {stored}];\n"
    )

    result = type_check(tmp_path, probe, polish, catalog=every_kind_catalog)

    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize("texts", [{}, {"home_note": "Nur {#strong}wichtig{/strong}"}], ids=["empty", "all marked"])
def test_the_loader_of_a_catalog_without_a_message_key_passes_tsc_strict(
    tmp_path: Path, catalog: CatalogBuilder, texts: dict[str, str]
) -> None:
    """LANG-26."""
    probe = (
        'import { messageText, type Message } from "./index";\n'
        "export const render = (message: Message) => message;\n"
        "export const text = messageText;\n"
    )

    target = render_translation(catalog(TranslationCatalog, "pl", texts), LanguageTag("de"))

    result = type_check(tmp_path, probe, target, catalog=catalog(SourceCatalog, "de", texts))

    assert result.returncode == 0, result.stdout


def test_a_loader_without_the_message_section_passes_tsc_strict(
    tmp_path: Path, every_kind_catalog: SourceCatalog, polish: str
) -> None:
    kept = 'import { languages, loadWords } from "./index";\nexport const kept = [languages, loadWords];\n'

    assert type_check(tmp_path, kept, polish, catalog=every_kind_catalog, messages=False).returncode == 0


@pytest.mark.parametrize(
    ("literal", "named"),
    [
        pytest.param('{ key: "home.note", values: {} }', "home.note", id="marked key"),
        pytest.param('{ key: "chat.greeting", values: {} }', "name", id="missing gap"),
        pytest.param('{ key: "chat.greeting", values: { name: "Eva", more: "x" } }', "never", id="unknown gap"),
        pytest.param('{ key: "chat.greeting", values: { name: 3 } }', "number", id="gap as a number"),
        pytest.param('{ key: "takes.count", values: { count: "3" } }', "string", id="count as a string"),
        pytest.param('{ key: "table.seats", values: { name: "Eva" } }', "count", id="family without its count"),
        pytest.param('{ key: "app.name", values: { name: "Eva" } }', "name", id="values on a plain key"),
        pytest.param('{ key: "app.nope", values: {} }', "app.nope", id="non-key"),
    ],
)
def test_a_message_that_misfits_its_key_fails_tsc_strict(
    tmp_path: Path, every_kind_catalog: SourceCatalog, polish: str, literal: str, named: str
) -> None:
    """LANG-26."""
    result = type_check(tmp_path, message_probe(literal), polish, catalog=every_kind_catalog)

    assert result.returncode != 0
    assert "consumer.ts" in result.stdout
    assert named in result.stdout


def test_a_consumer_reading_the_templates_module_passes_tsc_strict(
    tmp_path: Path, catalog: CatalogBuilder, every_kind: EveryKind
) -> None:
    """LANG-28."""
    source, *translations = every_kind
    templates = render_templates(
        catalog(SourceCatalog, *source), tuple(catalog(TranslationCatalog, *each) for each in translations)
    )
    probe = (
        'import { templates } from "./templates";\n'
        'const family = templates["pl"]?.["songs.left"];\n'
        'export const text: string = typeof family === "string" ? family : (family?.["other"] ?? "");\n'
    )

    result = type_check(tmp_path, probe, catalog=catalog(SourceCatalog, *source), templates=templates)

    assert result.returncode == 0, result.stdout
