from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import Callable

    from support.builders import CatalogSpec, ModuleTextBuilder

type Diagnostics = Callable[..., list[tuple[str, int, str]]]


@pytest.fixture(params=["diagnostics", "mypy_diagnostics"], ids=["pyright", "mypy"])
def check(request: pytest.FixtureRequest) -> Diagnostics:
    """Each of the two type checkers an app runs over the module, both in strict mode."""
    return request.getfixturevalue(request.param)


def lines_reported(found: list[tuple[str, int, str]]) -> set[tuple[str, int]]:
    return {(file, line) for file, line, _ in found}


@pytest.fixture
def scenario() -> Callable[[str], tuple[tuple[CatalogSpec, ...], str]]:
    """The catalogs of a kind of catalog and a caller of the module generated from them."""

    def build(kind: str) -> tuple[tuple[CatalogSpec, ...], str]:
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
        scenarios: dict[str, tuple[tuple[CatalogSpec, ...], str]] = {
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
        }
        return scenarios[kind]

    return build


@pytest.mark.parametrize(
    ("kind", "messages"),
    [
        *[
            pytest.param(kind, messages, id=f"{kind}, {'with' if messages else 'without'} messages")
            for kind in ["plain texts only", "gaps only", "plural families only", "mixed"]
            for messages in (True, False)
        ],
        pytest.param("empty", True, id="empty"),
    ],
)
def test_a_generated_module_and_its_caller_pass_the_strict_type_check(
    check: Diagnostics,
    module_text: ModuleTextBuilder,
    scenario: Callable[[str], tuple[tuple[CatalogSpec, ...], str]],
    kind: str,
    messages: bool,
) -> None:
    catalogs, caller = scenario(kind)

    assert check(words=module_text(catalogs[0], *catalogs[1:], messages=messages), caller=caller) == []


PLAIN = {"app_name": "Skat"}
GAPS = {"chat_greeting": "Hallo {name}"}
FAMILIES = {"table_seats_one": "{count} Platz für {name}", "table_seats_other": "{count} Plätze für {name}"}
CASE_GAPS = {"g_h": "{app} {name}", "i_j": "{appName}", "e_f": "{class} und {count}"}
MARKED = {"home_note": "Nur {#strong}wichtig{/strong}"}
EVERY_SHAPE = PLAIN | GAPS | FAMILIES | MARKED | {"takes_count": "{count} Takes"}
MORE_THAN_FIFTY_GAP_SETS = EVERY_SHAPE | {f"many_k{number}": f"{{gap{number}}}" for number in range(60)}
MESSAGE_IMPORT = "import words\n\n"
RIGHT_CALLS = (
    'sentence: str = words.message_text("de", words.message_of("chat.greeting", {"name": "Eva"}))\n'
    'sentence = words.message_text("de", words.message["chat.greeting"](name="Eva"))\n'
)


@pytest.mark.parametrize(
    ("texts", "caller"),
    [
        pytest.param(
            PLAIN,
            MESSAGE_IMPORT + 'message: words.Message = words.message["app.name"]()',
            id="one signature without gaps",
        ),
        pytest.param(
            GAPS,
            MESSAGE_IMPORT + RIGHT_CALLS,
            id="one signature with gaps",
        ),
        pytest.param(
            {"table_seats_one": "{count} Platz", "table_seats_other": "{count} Plätze"},
            MESSAGE_IMPORT + 'message: words.Message = words.message["table.seats"](count=3)',
            id="one signature of plural families",
        ),
        pytest.param(
            FAMILIES,
            MESSAGE_IMPORT + 'message: words.Message = words.message["table.seats"](count=3, name="Eva")',
            id="one signature of a count and a gap",
        ),
        pytest.param(
            EVERY_SHAPE,
            MESSAGE_IMPORT
            + RIGHT_CALLS
            + 'message = words.message["app.name"]()\n'
            + 'message = words.message["table.seats"](count=3, name="Eva")\n'
            + 'message = words.message["takes.count"](count=3)\n',
            id="many signatures",
        ),
        pytest.param(
            {"key_label": "{key}", "self_label": "{self}", "values_label": "{values}"},
            MESSAGE_IMPORT
            + 'message: words.Message = words.message["key.label"](key="tempo")\n'
            + 'message = words.message["self.label"](self="tempo")\n'
            + 'message = words.message["values.label"](values="tempo")\n',
            id="gaps named like the parameters of a constructor",
        ),
        pytest.param(
            {"e_f": "{class} und {count}", "app_name": "x"},
            MESSAGE_IMPORT + 'message: words.Message = words.message_of("e.f", {"class": "x", "count": 1})',
            id="a gap named after a keyword",
        ),
        pytest.param(
            CASE_GAPS,
            MESSAGE_IMPORT
            + 'message: words.Message = words.message["g.h"](app="x", name="y")\n'
            + 'message = words.message["i.j"](appName="x")\n',
            id="gap sets that differ in case",
        ),
        pytest.param(
            MORE_THAN_FIFTY_GAP_SETS,
            MESSAGE_IMPORT
            + RIGHT_CALLS
            + 'message = words.message["app.name"]()\n'
            + 'message = words.message["many.k59"](gap59="x")\n',
            id="more than fifty gap sets",
        ),
    ],
)
def test_a_caller_passing_the_gaps_of_a_key_to_the_message_functions_passes_the_strict_type_check(
    check: Diagnostics, module_text: ModuleTextBuilder, texts: dict[str, str], caller: str
) -> None:
    """LANG-26."""
    assert check(words=module_text(("de", texts)), caller=caller) == []


WRONG_CALLS_OF_EVERY_SHAPE = [
    'words.message["chat.greeting"]()',
    'words.message["chat.greeting"](name=3)',
    'words.message["chat.greeting"](name="Eva", more="x")',
    'words.message["table.seats"](count="3", name="Eva")',
    'words.message["table.seats"](name="Eva")',
    'words.message["takes.count"](count="3")',
    'words.message["app.name"](name="Eva")',
    'words.message["app.nope"]()',
    'words.message["home.note"]()',
    'words.message["app.name"] = words.message["app.name"]',
]


@pytest.mark.parametrize(
    ("texts", "calls"),
    [
        pytest.param(EVERY_SHAPE, WRONG_CALLS_OF_EVERY_SHAPE, id="many signatures"),
        pytest.param(MORE_THAN_FIFTY_GAP_SETS, WRONG_CALLS_OF_EVERY_SHAPE, id="more than fifty gap sets"),
        pytest.param(
            GAPS,
            [
                'words.message["chat.greeting"]()',
                'words.message["chat.greeting"](name=3)',
                'words.message["chat.greeting"](more="x")',
            ],
            id="one signature with gaps",
        ),
        pytest.param(
            PLAIN,
            ['words.message["app.name"](name="Eva")', 'words.message["app.nope"]()'],
            id="one signature without gaps",
        ),
        pytest.param(
            CASE_GAPS,
            [
                'words.message["g.h"](appName="x")',
                'words.message["i.j"](app="x", name="y")',
                'words.message["e.f"](count=1)',
            ],
            id="gap sets that differ in case",
        ),
    ],
)
def test_a_caller_passing_wrong_gaps_or_a_wrong_key_to_message_fails_the_strict_type_check_at_every_call(
    check: Diagnostics, module_text: ModuleTextBuilder, texts: dict[str, str], calls: list[str]
) -> None:
    """LANG-26."""
    found = check(words=module_text(("de", texts)), caller=MESSAGE_IMPORT + "\n".join(calls))

    assert lines_reported(found) == {("caller", line) for line in range(3, 3 + len(calls))}, found


KEY_OF_TYPE_STR = "def build(key: str) -> None: words.message[key]()"


@pytest.mark.parametrize(
    ("strict", "calls"),
    [
        pytest.param(True, [KEY_OF_TYPE_STR], id="a key of type str, strict"),
        pytest.param(False, [*WRONG_CALLS_OF_EVERY_SHAPE, KEY_OF_TYPE_STR], id="every wrong call, not strict"),
    ],
)
def test_mypy_refuses_a_key_of_type_str_and_without_strict_every_wrong_call_of_more_than_fifty_gap_sets(
    mypy_diagnostics: Diagnostics, module_text: ModuleTextBuilder, strict: bool, calls: list[str]
) -> None:
    """LANG-26."""
    words = module_text(("de", MORE_THAN_FIFTY_GAP_SETS))

    found = mypy_diagnostics(strict=strict, words=words, caller=MESSAGE_IMPORT + "\n".join(calls))

    assert lines_reported(found) == {("caller", line) for line in range(3, 3 + len(calls))}, found


@pytest.mark.parametrize("texts", [{}, MARKED], ids=["empty", "all marked"])
def test_a_module_of_a_catalog_without_a_message_key_has_no_message_functions(
    check: Diagnostics, module_text: ModuleTextBuilder, texts: dict[str, str]
) -> None:
    found = check(words=module_text(("de", texts)), caller="import words\n\nwords.message\nwords.message_text\n")

    assert lines_reported(found) == {("caller", 3), ("caller", 4)}, found
