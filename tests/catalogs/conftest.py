import importlib.util
import json
import subprocess
from typing import TYPE_CHECKING, cast

import pytest

from design.catalogs.catalog import Entry, Key, LanguageTag, SourceCatalog, TranslationCatalog
from design.catalogs.declaration import DEFAULT
from design.catalogs.po_file import plural_rule
from design.catalogs.python_module import render
from design.catalogs.typescript import render as render_typescript
from design.catalogs.typescript import render_loader, render_translation

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence
    from pathlib import Path

    from support.builders import (
        BlockBuilder,
        CatalogBuilder,
        CatalogSpec,
        CatalogTextBuilder,
        DeclareWriter,
        EveryKind,
        MessagesProbe,
        MessageToken,
        ModuleTextBuilder,
        RunLoader,
        SourceCatalogBuilder,
        WordsModule,
    )

SOURCE_LANGUAGE = DEFAULT.source.value


def header(language: str) -> str:
    return f'msgid ""\nmsgstr ""\n"Language: {language}\\n"\n"Content-Type: text/plain; charset=UTF-8\\n"\n'


@pytest.fixture
def catalog() -> CatalogBuilder:
    """A catalog of the given kind, from a language and its `surface_name: text` pairs."""

    def build[T: (SourceCatalog, TranslationCatalog)](kind: type[T], language: str, texts: Mapping[str, str]) -> T:
        return kind(
            language=LanguageTag(language),
            entries=tuple(Entry(key=Key(key.replace("_", ".")), text=text) for key, text in texts.items()),
        )

    return build


@pytest.fixture
def source_catalog(catalog: CatalogBuilder) -> SourceCatalogBuilder:
    """The German source catalog of `surface_name=text` pairs."""

    def build(**texts: str) -> SourceCatalog:
        return catalog(SourceCatalog, "de", texts)

    return build


@pytest.fixture
def module_text(catalog: CatalogBuilder) -> ModuleTextBuilder:
    """The module of a source and its translations, each given as a language and its `surface_name: text` pairs, with
    the message section unless `messages` is off."""

    def build(source: CatalogSpec, *translations: CatalogSpec, messages: bool = True) -> str:
        return render(
            catalog(SourceCatalog, *source),
            tuple(catalog(TranslationCatalog, *translation) for translation in translations),
            plural_rule,
            messages=messages,
        )

    return build


@pytest.fixture
def block() -> BlockBuilder:
    """One catalog entry as gettext writes it; `context=None` leaves the msgctxt out."""

    def build(context: str | None, text: str, translation: str = "", *, fuzzy: bool = False) -> str:
        return (
            ("#, fuzzy\n" if fuzzy else "")
            + (f'msgctxt "{context}"\n' if context is not None else "")
            + f'msgid "{text}"\nmsgstr "{translation}"\n'
        )

    return build


@pytest.fixture
def catalog_text() -> CatalogTextBuilder:
    def build(*blocks: str, language: str = SOURCE_LANGUAGE) -> str:
        return "\n".join((header(language), *blocks))

    return build


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An app repository the command runs in."""
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def source_path(project: Path) -> Path:
    return project / DEFAULT.catalogs / f"{SOURCE_LANGUAGE}.po"


@pytest.fixture
def declare(project: Path) -> DeclareWriter:
    """Writes the app's root pyproject.toml with a `[tool.design-catalogs]` table of the given keys."""

    def write(**table: str | bool) -> None:
        lines = ["[tool.design-catalogs]", *(f"{key} = {json.dumps(value)}" for key, value in table.items())]
        (project / "pyproject.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")

    return write


@pytest.fixture
def import_module() -> Callable[[Path], WordsModule]:
    """Imports a Python file the way an app does."""

    def load(path: Path) -> WordsModule:
        spec = importlib.util.spec_from_file_location(path.stem, path)
        assert spec is not None
        assert spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return cast("WordsModule", module)

    return load


@pytest.fixture
def write_catalog(project: Path) -> Callable[[str, str | bytes], Path]:
    """Writes the catalog file of one language, the source's or a translation's."""

    def write(language: str, content: str | bytes) -> Path:
        path = project / DEFAULT.catalogs / f"{language}.po"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        return path

    return write


@pytest.fixture
def write_source(write_catalog: Callable[[str, str | bytes], Path]) -> Callable[[str | bytes], Path]:
    def write(content: str | bytes) -> Path:
        return write_catalog(SOURCE_LANGUAGE, content)

    return write


@pytest.fixture
def module_for(project: Path) -> Callable[[str], Path]:
    def path_for(language: str) -> Path:
        return project / DEFAULT.typescript / f"{language}.ts"

    return path_for


@pytest.fixture
def evaluate(tmp_path: Path) -> Callable[[dict[str, str], str], object]:
    """Writes generated modules by file name, runs the probe (a module body that prints one JSON value) in Node
    and returns that value."""

    def run(modules: dict[str, str], probe: str) -> object:
        for name, module in modules.items():
            (tmp_path / name).write_text(module, encoding="utf-8")
        result = subprocess.run(
            ["node", "--input-type=module", "--eval", probe],
            cwd=tmp_path,
            check=True,
            capture_output=True,
            text=True,
        )
        return json.loads(result.stdout)

    return run


@pytest.fixture
def load(tmp_path: Path, import_module: Callable[[Path], WordsModule]) -> Callable[[str], WordsModule]:
    """Imports module text the way an app does: as a file on disk."""

    def import_text(text: str) -> WordsModule:
        path = tmp_path / "words.py"
        path.write_text(text, encoding="utf-8")
        return import_module(path)

    return import_text


@pytest.fixture
def run_loader(catalog: CatalogBuilder, evaluate: Callable[[dict[str, str], str], object]) -> RunLoader:
    """Runs a probe over the loader and the modules of the given catalogs, each a language and its texts, the first
    the source (by default `de` and `pl` with one plain text), in Node; the loader has the message section unless
    `messages` is off.

    The modules import each other by their `.js` ending, which a bundler maps to the `.ts` file; the hook does the
    same for Node.
    """

    def run(probe: str, *catalogs: CatalogSpec, messages: bool = True) -> object:
        specs: Sequence[CatalogSpec] = catalogs or (
            ("de", {"table_seatFree": "Frei"}),
            ("pl", {"table_seatFree": "Wolne"}),
        )
        source = catalog(SourceCatalog, *specs[0])
        translations = [catalog(TranslationCatalog, *texts) for texts in specs[1:]]
        hook = (
            "export async function resolve(specifier, context, next) {"
            " try { return await next(specifier, context); }"
            " catch { return next(specifier.replace(/\\.js$/, '.ts'), context); } }"
        )
        modules = {
            f"{source.language.value}.ts": render_typescript(source),
            **{
                f"{translation.language.value}.ts": render_translation(translation, source.language)
                for translation in translations
            },
            "index.ts": render_loader(
                source, tuple(translation.language for translation in translations), messages=messages
            ),
        }
        return evaluate(
            modules,
            'import { register } from "node:module";'
            f"register({json.dumps('data:text/javascript,' + hook)});"
            f'const loader = await import("./index.ts"); {probe}',
        )

    return run


@pytest.fixture
def messages_probe() -> MessagesProbe:
    """The probe for `run_loader` that renders each token with `messageText` of every language's words and writes
    `{language: [sentence, ...]}`; `after` is more script that sets further keys of `result` before it writes."""

    def probe(tokens: Sequence[MessageToken], after: str = "") -> str:
        return (
            f"const tokens = {json.dumps(tokens)}; const result = {{}};"
            "for (const language of loader.languages) {"
            " const words = await loader.loadWords(language);"
            " result[language] = tokens.map((token) => loader.messageText(words, token)); }"
            f"{after}process.stdout.write(JSON.stringify(result));"
        )

    return probe


@pytest.fixture
def every_kind() -> EveryKind:
    """The scratch catalogs holding every kind of key (a plain text, a gap, a plain text with a count, two plural
    families and a marked text) in German, English and Polish, each a language and its texts, the source first."""
    return (
        (
            "de",
            {
                "app_name": "Skat",
                "chat_greeting": "Hallo {name}",
                "takes_count": "{count} Takes",
                "table_seats_one": "{count} Platz für {name}",
                "table_seats_other": "{count} Plätze für {name}",
                "songs_left_one": "Ein Song übrig",
                "songs_left_other": "{count} Songs übrig",
                "home_note": "Nur {#strong}wichtig{/strong}",
            },
        ),
        (
            "en",
            {
                "app_name": "Skat",
                "chat_greeting": "Hello {name}",
                "takes_count": "{count} takes",
                "table_seats_one": "{count} seat for {name}",
                "table_seats_other": "{count} seats for {name}",
                "songs_left_one": "One song left",
                "songs_left_other": "{count} songs left",
                "home_note": "Only {#strong}important{/strong}",
            },
        ),
        (
            "pl",
            {
                "app_name": "Skat",
                "chat_greeting": "Cześć {name}",
                "takes_count": "{count} ujęć",
                "table_seats_one": "{count} miejsce dla {name}",
                "table_seats_few": "{count} miejsca dla {name}",
                "table_seats_many": "{count} miejsc dla {name}",
                "table_seats_other": "{count} miejsca dla {name}",
                "songs_left_one": "Jedna piosenka",
                "songs_left_few": "{count} piosenki",
                "songs_left_many": "{count} piosenek",
                "songs_left_other": "{count} piosenki",
                "home_note": "Tylko {#strong}ważne{/strong}",
            },
        ),
    )


@pytest.fixture
def written_messages(
    module_text: ModuleTextBuilder, load: Callable[[str], WordsModule], every_kind: EveryKind
) -> tuple[list[MessageToken], dict[str, list[str]]]:
    """The tokens the Python module of `every_kind` writes for one text of each kind that can be sent, and the
    sentence of each in every language."""
    module = load(module_text(*every_kind))
    tokens = [
        module.message["app.name"](),
        module.message["chat.greeting"](name="Eva"),
        module.message["takes.count"](count=3),
        module.message["table.seats"](count=3, name="Eva"),
        module.message["songs.left"](count=5),
    ]
    sentences = {
        "de": ["Skat", "Hallo Eva", "3 Takes", "3 Plätze für Eva", "5 Songs übrig"],
        "en": ["Skat", "Hello Eva", "3 takes", "3 seats for Eva", "5 songs left"],
        "pl": ["Skat", "Cześć Eva", "3 ujęć", "3 miejsca dla Eva", "5 piosenek"],
    }
    return tokens, sentences
