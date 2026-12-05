import json
import subprocess
from pathlib import Path

import pytest

REPOSITORY = Path(__file__).resolve().parent.parent.parent


@pytest.fixture
def diagnostics(tmp_path):
    """The pyright strict findings of the files written to a temporary directory, as `rule: message` lines."""

    def check(**files: str) -> list[str]:
        for name, content in files.items():
            (tmp_path / f"{name}.py").write_text(content, encoding="utf-8")
        (tmp_path / "pyrightconfig.json").write_text(
            json.dumps({"typeCheckingMode": "strict", "pythonVersion": "3.14"}), encoding="utf-8"
        )
        result = subprocess.run(
            ["pnpm", "exec", "pyright", "--outputjson", "--project", str(tmp_path)],
            cwd=REPOSITORY,
            capture_output=True,
            text=True,
            check=False,
        )
        report = json.loads(result.stdout)
        return [f"{item.get('rule')}: {item['message']}" for item in report["generalDiagnostics"]]

    return check


@pytest.fixture
def scenario():
    """The catalogs of a kind of catalog and a caller of the module generated from them."""

    def build(kind: str) -> tuple[tuple[tuple[str, dict[str, str]], ...], str]:
        plain = {"app_name": "Skat"}
        gaps = {"chat_greeting": "Hallo {name}"}
        families = {"table_seats_one": "{count} Platz", "table_seats_other": "{count} Plätze"}
        polish_families = {
            "table_seats_one": "{count} miejsce",
            "table_seats_few": "{count} miejsca",
            "table_seats_many": "{count} miejsc",
            "table_seats_other": "{count} miejsca",
        }
        text_import = "from words import text\n\n"
        return {
            "plain texts only": ((("de", plain),), text_import + 'sentence = text("de", "app.name")'),
            "gaps only": ((("de", gaps),), text_import + 'sentence = text("de", "chat.greeting", name="Eva")'),
            "plural families only": (
                (("de", families),),
                text_import + 'sentence = text("de", "table.seats", count=3)',
            ),
            "mixed": (
                (("de", plain | gaps | families), ("pl", plain | gaps | polish_families)),
                text_import + 'sentence = text("pl", "table.seats", count=3) + text("de", "chat.greeting", name="Eva")',
            ),
            "empty": (
                (("de", {}),),
                "from words import SOURCE_LANGUAGE, WORDS\n\nwords = WORDS[SOURCE_LANGUAGE]",
            ),
        }[kind]

    return build


@pytest.mark.parametrize("kind", ["plain texts only", "gaps only", "plural families only", "mixed", "empty"])
def test_a_generated_module_and_its_caller_pass_pyright_strict(diagnostics, module_text, scenario, kind):
    catalogs, caller = scenario(kind)

    assert diagnostics(words=module_text(*catalogs), caller=caller) == []


PLAIN = {"app_name": "Skat"}
GAPS = {"chat_greeting": "Hallo {name}"}
FAMILIES = {"table_seats_one": "{count} Platz für {name}", "table_seats_other": "{count} Plätze für {name}"}
MARKED = {"home_note": "Nur {#strong}wichtig{/strong}"}
MESSAGE_IMPORT = "import words\n\n"
RIGHT_CALLS = (
    'sentence: str = words.message_text("de", words.message_of("chat.greeting", {"name": "Eva"}))\n'
    'sentence = words.message_text("de", words.message("chat.greeting", name="Eva"))\n'
)


@pytest.mark.parametrize(
    ("texts", "caller"),
    [
        pytest.param(
            PLAIN,
            MESSAGE_IMPORT + 'sentence: str = words.message_text("de", words.message("app.name"))',
            id="one signature without gaps",
        ),
        pytest.param(
            GAPS,
            MESSAGE_IMPORT + RIGHT_CALLS,
            id="one signature with gaps",
        ),
        pytest.param(
            {"table_seats_one": "{count} Platz", "table_seats_other": "{count} Plätze"},
            MESSAGE_IMPORT + 'sentence: str = words.message_text("de", words.message("table.seats", count=3))',
            id="one signature of plural families",
        ),
        pytest.param(
            FAMILIES,
            MESSAGE_IMPORT + 'sentence: str = words.message_text("de", words.message("table.seats", count=3, name="Eva"))',
            id="one signature of a count and a gap",
        ),
        pytest.param(
            PLAIN | GAPS | FAMILIES | MARKED | {"takes_count": "{count} Takes", "key_label": "{key}"},
            MESSAGE_IMPORT
            + RIGHT_CALLS
            + 'sentence = words.message_text("de", words.message("app.name"))\n'
            + 'sentence = words.message_text("de", words.message("table.seats", count=3, name="Eva"))\n'
            + 'sentence = words.message_text("de", words.message("takes.count", count=3))\n'
            + 'sentence = words.message_text("de", words.message("key.label", key="tempo"))\n',
            id="many signatures",
        ),
        pytest.param(
            {"e_f": "{class} und {count}", "app_name": "x"},
            MESSAGE_IMPORT + 'sentence: str = words.message_text("de", words.message_of("e.f", {"class": "x", "count": 1}))',
            id="a gap named after a keyword",
        ),
    ],
)
def test_a_caller_passing_the_gaps_of_a_key_to_the_message_functions_passes_pyright_strict(
    diagnostics, module_text, texts, caller
):
    """LANG-26."""
    assert diagnostics(words=module_text(("de", texts)), caller=caller) == []


@pytest.mark.parametrize(
    ("texts", "calls"),
    [
        pytest.param(
            PLAIN | GAPS | FAMILIES | MARKED | {"takes_count": "{count} Takes"},
            [
                'words.message("chat.greeting")',
                'words.message("chat.greeting", name=3)',
                'words.message("chat.greeting", name="Eva", more="x")',
                'words.message("table.seats", count="3", name="Eva")',
                'words.message("table.seats", name="Eva")',
                'words.message("takes.count", count="3")',
                'words.message("app.name", name="Eva")',
                'words.message("app.nope")',
                'words.message("home.note")',
            ],
            id="many signatures",
        ),
        pytest.param(
            GAPS,
            ['words.message("chat.greeting")', 'words.message("chat.greeting", name=3)', 'words.message("chat.greeting", more="x")'],
            id="one signature with gaps",
        ),
        pytest.param(
            PLAIN, ['words.message("app.name", name="Eva")', 'words.message("app.nope")'], id="one signature without gaps"
        ),
    ],
)
def test_a_caller_passing_wrong_gaps_or_a_wrong_key_to_message_fails_pyright_strict_at_every_call(
    diagnostics, module_text, texts, calls
):
    """LANG-26."""
    found = diagnostics(words=module_text(("de", texts)), caller="import words\n\n" + "\n".join(calls))

    assert len(found) == len(calls)


@pytest.mark.parametrize("texts", [{}, MARKED], ids=["empty", "all marked"])
def test_a_module_of_a_catalog_without_a_message_key_has_no_message_functions(diagnostics, module_text, texts):
    """LANG-26."""
    found = diagnostics(words=module_text(("de", texts)), caller="import words\n\nwords.message\n")

    assert "reportAttributeAccessIssue" in {line.split(":")[0] for line in found}
