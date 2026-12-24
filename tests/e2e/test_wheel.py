import configparser
import email
import functools
import hashlib
import http.server
import json
import os
import re
import subprocess
import sys
import threading
import tomllib
import zipfile
from pathlib import Path
from typing import TYPE_CHECKING, override

import coverage
import pytest

from design.catalogs.command import MISSING_EXTRA
from design.catalogs.po_file import read_catalog

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

REPOSITORY = Path(__file__).resolve().parent.parent.parent


@pytest.fixture(scope="module")
def installed_package(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path]:
    """The package as a consumer gets it: built into a wheel, unpacked, imported from there."""
    root = tmp_path_factory.mktemp("wheel")
    subprocess.run(
        ["uv", "build", "--wheel", "--out-dir", str(root), str(REPOSITORY)],
        check=True,
        capture_output=True,
    )
    (wheel,) = root.glob("*.whl")
    unpacked = root / "site"
    zipfile.ZipFile(wheel).extractall(unpacked)
    probe = (
        "import sys; sys.path.insert(0, sys.argv[1]);"
        "from importlib.resources import files;"
        "print(files('design') / 'static')"
    )
    static = subprocess.run(
        [sys.executable, "-I", "-c", probe, str(unpacked)],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    return wheel, Path(static)


def test_wheel_top_level_is_the_design_package_and_its_dist_info(installed_package: tuple[Path, Path]) -> None:
    wheel, _ = installed_package
    top_level = {name.split("/")[0] for name in zipfile.ZipFile(wheel).namelist()}
    assert top_level == {"design", f"{wheel.name.split('-py3')[0]}.dist-info"}


def test_design_resolves_inside_the_unpacked_wheel(installed_package: tuple[Path, Path]) -> None:
    wheel, static = installed_package
    assert static.is_relative_to(wheel.parent / "site")


def test_wheel_holds_the_stylesheet_the_fonts_and_both_licences(
    installed_package: tuple[Path, Path], font_files: set[str], licences: set[str]
) -> None:
    _, static = installed_package
    assert (static / "design.css").is_file()
    assert {path.name for path in (static / "fonts").iterdir()} == font_files | licences


def test_wheel_stylesheet_is_byte_equal_to_the_source_stylesheet(installed_package: tuple[Path, Path]) -> None:
    _, static = installed_package
    source = REPOSITORY / "src" / "design" / "static" / "design.css"
    assert (static / "design.css").read_bytes() == source.read_bytes()


def test_wheel_holds_only_data_and_no_tests(installed_package: tuple[Path, Path]) -> None:
    wheel, _ = installed_package
    names = zipfile.ZipFile(wheel).namelist()
    assert not [name for name in names if name.startswith("tests")]
    assert not [name for name in names if name.endswith((".po", ".pot"))]


def test_the_wheels_python_modules_hold_one_test_helper_beside_the_words_and_the_catalogs(
    installed_package: tuple[Path, Path],
) -> None:
    """LANG-8."""
    wheel, _ = installed_package
    names = zipfile.ZipFile(wheel).namelist()
    python_entries = {name.split("/")[1] for name in names if name.startswith("design/") and name.endswith(".py")}
    assert python_entries == {"__init__.py", "catalogs", "testing.py", "words.py"}


def test_wheel_holds_no_svelte_component_and_no_component_build(installed_package: tuple[Path, Path]) -> None:
    wheel, _ = installed_package
    names = zipfile.ZipFile(wheel).namelist()
    assert not [name for name in names if name.endswith(".svelte") or "svelte-dist" in name]


def test_every_url_in_the_stylesheet_names_a_font_in_the_wheel(
    installed_package: tuple[Path, Path], font_files: set[str], stylesheet_urls: Callable[[Path], list[str]]
) -> None:
    _, static = installed_package
    urls = stylesheet_urls(static / "design.css")
    assert len(urls) == len(font_files)
    for url in urls:
        assert (static / url).is_file(), url


def top_level_rules(stylesheet: str) -> dict[str, list[str]]:
    """Selector to body of each top-level rule; raises when braces do not balance."""
    rules: dict[str, list[str]] = {}
    depth, selector_start, body_start, selector = 0, 0, 0, ""
    for index, character in enumerate(stylesheet):
        if character == "{":
            if depth == 0:
                selector = " ".join(stylesheet[selector_start:index].split())
                body_start = index + 1
            depth += 1
        elif character == "}":
            depth -= 1
            assert depth >= 0, "closing brace without opening brace"
            if depth == 0:
                rules.setdefault(selector, []).append(stylesheet[body_start:index])
                selector_start = index + 1
    assert depth == 0, "unclosed rule"
    return rules


def test_every_class_the_stylesheet_reference_documents_is_a_selector_of_the_stylesheet(
    installed_package: tuple[Path, Path],
) -> None:
    _, static = installed_package
    reference = (REPOSITORY / "docs" / "stylesheet.md").read_text()
    documented = {name for attribute in re.findall(r'class="([^"]+)"', reference) for name in attribute.split()}
    selectors = " ".join(top_level_rules((static / "design.css").read_text()))
    drawn = set(re.findall(r"\.([a-z][a-z0-9-]*)", selectors))
    assert documented
    assert documented <= drawn, documented - drawn


def test_the_stylesheet_uses_no_light_dark_function(installed_package: tuple[Path, Path]) -> None:
    _, static = installed_package
    assert "light-dark(" not in (static / "design.css").read_text()


LIGHT_SELECTOR = ":root, [data-theme='light']"
STAGE_SELECTOR = ":root"
DARK_SELECTOR = "[data-theme='dark']"


def body_of(rules: dict[str, list[str]], selector: str) -> str:
    """Body of the one top-level rule whose selector list names every member of the selector."""
    wanted = {part.strip() for part in selector.split(",")}
    (body,) = [
        body
        for selectors, bodies in rules.items()
        if wanted <= {part.strip() for part in selectors.split(",")}
        for body in bodies
    ]
    return body


def test_light_is_the_no_choice_case_and_dark_follows_the_device_or_the_attribute(
    installed_package: tuple[Path, Path],
) -> None:
    _, static = installed_package
    rules = top_level_rules((static / "design.css").read_text())
    (device_dark,) = rules["@media (prefers-color-scheme: dark)"]
    assert ":root:not([data-theme='light'])" in device_dark
    bodies = {
        ("light", "no attribute"): body_of(rules, LIGHT_SELECTOR),
        ("dark", "attribute"): body_of(rules, DARK_SELECTOR),
        ("dark", "device"): device_dark,
    }
    for (scheme, case), body in bodies.items():
        assert re.search(r"^\s+--bg:", body, re.MULTILINE), case
        assert re.search(rf"^\s+color-scheme: {scheme};", body, re.MULTILINE), case


COLOUR = re.compile(r"#[0-9a-f]{3,8}|rgba?\([0-9., ]+\)")


def declarations(body: str) -> dict[str, str]:
    """Custom property and color-scheme declarations of a rule body, name to value."""
    return dict(re.findall(r"^\s+(--[a-z0-9-]+|color-scheme):\s*(.+?);$", body, re.MULTILINE))


@pytest.fixture
def scheme_declarations(installed_package: tuple[Path, Path]) -> dict[str, dict[str, str]]:
    _, static = installed_package
    rules = top_level_rules((static / "design.css").read_text())
    (device_dark,) = rules["@media (prefers-color-scheme: dark)"]
    (stage,) = rules[STAGE_SELECTOR]
    return {
        "stage": declarations(stage),
        "light": declarations(body_of(rules, LIGHT_SELECTOR)),
        "dark attribute": declarations(body_of(rules, DARK_SELECTOR)),
        "dark device": declarations(device_dark.split("{", 1)[1].rsplit("}", 1)[0]),
    }


def test_token_list_holds_exactly_the_properties_the_stylesheet_defines(
    installed_package: tuple[Path, Path], scheme_declarations: dict[str, dict[str, str]]
) -> None:
    _, static = installed_package
    listing = subprocess.run(
        [str(REPOSITORY / "scripts" / "list_tokens"), str(static / "design.css")],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.split()
    defined = {name for declared in scheme_declarations.values() for name in declared if name.startswith("--")}
    assert listing == sorted(defined)


def test_the_stage_tokens_are_the_same_in_both_themes_and_no_theme_block_redefines_them(
    scheme_declarations: dict[str, dict[str, str]],
) -> None:
    stage = scheme_declarations["stage"].keys()
    assert stage
    for case in ("light", "dark attribute", "dark device"):
        assert not stage & scheme_declarations[case].keys(), case


def test_every_colour_token_of_light_is_defined_in_both_dark_blocks_as_a_colour(
    scheme_declarations: dict[str, dict[str, str]],
) -> None:
    light = scheme_declarations["light"]
    colour_tokens = {name for name, value in light.items() if COLOUR.fullmatch(value)}
    assert colour_tokens
    for case in ("dark attribute", "dark device"):
        assert colour_tokens <= scheme_declarations[case].keys(), case
        for name in colour_tokens:
            assert COLOUR.fullmatch(scheme_declarations[case][name]), (case, name)


def test_the_tokens_dark_does_not_redefine_are_no_colours(scheme_declarations: dict[str, dict[str, str]]) -> None:
    light = scheme_declarations["light"]
    for case in ("dark attribute", "dark device"):
        for name in light.keys() - scheme_declarations[case].keys():
            assert not COLOUR.fullmatch(light[name]), (case, name)


def test_both_dark_blocks_define_the_same_values_in_full(scheme_declarations: dict[str, dict[str, str]]) -> None:
    assert scheme_declarations["dark attribute"] == scheme_declarations["dark device"]


def test_wheel_installs_the_declared_commands_and_offers_the_declared_extras(
    installed_package: tuple[Path, Path],
) -> None:
    wheel, _ = installed_package
    archive = zipfile.ZipFile(wheel)
    (entry_points_name,) = [name for name in archive.namelist() if name.endswith(".dist-info/entry_points.txt")]
    (metadata_name,) = [name for name in archive.namelist() if name.endswith(".dist-info/METADATA")]
    entry_points = configparser.ConfigParser()
    entry_points.read_string(archive.read(entry_points_name).decode())
    metadata = email.message_from_string(archive.read(metadata_name).decode())
    declared = tomllib.loads((REPOSITORY / "pyproject.toml").read_text())["project"]

    assert dict(entry_points["console_scripts"]) == declared["scripts"]
    provides = metadata.get_all("Provides-Extra")
    assert provides is not None
    assert sorted(provides) == sorted(declared["optional-dependencies"])
    shipped = metadata.get_all("Requires-Dist")
    assert shipped is not None
    for extra, requirements in declared["optional-dependencies"].items():
        for requirement in requirements:
            matched = re.match(r"[A-Za-z0-9_.-]+", requirement)
            assert matched is not None
            name = matched[0].lower()
            assert any(
                line.lower().startswith(name) and re.search(rf"extra == ['\"]{extra}['\"]", line) for line in shipped
            ), (extra, requirement)
    assert len(shipped) == len(declared["dependencies"]) + sum(
        len(requirements) for requirements in declared["optional-dependencies"].values()
    )


@pytest.fixture
def wheel_environment(installed_package: tuple[Path, Path], tmp_path: Path) -> dict[str, str]:
    """The environment of a subprocess that imports the wheel; it adds its measurement to the run that spawned it."""
    wheel, _ = installed_package
    running = coverage.Coverage.current()
    if running is None:
        return dict(os.environ)
    measurement = tmp_path / "measurement.rc"
    site_package = wheel.parent / "site" / "design"
    omitted = [
        site_package / Path(pattern).name
        for pattern in running.config.run_omit or []
        if "design" in Path(pattern).parts
    ]
    # the probe adds its data to the run that spawned it, so it takes that run's mode, data file and omissions; it
    # measures by path, since a source package would also record the installed files it never executed
    measurement.write_text(
        f"[run]\nparallel = true\nbranch = {running.config.branch}\n"
        f"include = {site_package / '*'}\n"
        f"omit = {','.join(map(str, omitted))}\n"
        f"data_file = {Path(running.config.data_file).resolve()}\n"
    )
    return {**os.environ, "COVERAGE_PROCESS_START": str(measurement)}


@pytest.fixture
def run_declared_command(
    installed_package: tuple[Path, Path], wheel_environment: dict[str, str], tmp_path: Path
) -> Callable[..., subprocess.CompletedProcess[str]]:
    """Runs the declared console script from the unpacked wheel in an empty project; only the wheel is importable."""
    wheel, _ = installed_package
    module, function = tomllib.loads((REPOSITORY / "pyproject.toml").read_text())["project"]["scripts"][
        "design-catalogs"
    ].split(":")
    probe = (
        "import importlib, sys; sys.path[:0] = sys.argv[1:];"
        "import coverage; coverage.process_startup();"
        f"sys.exit(getattr(importlib.import_module({module!r}), {function!r})([]))"
    )
    # -S keeps the environment's site-packages, and so Babel, out of the import path; a directory holding only a link
    # to the coverage package lets the probe measure itself without them
    coverage_only = tmp_path / "coverage-only"
    coverage_only.mkdir()
    (coverage_only / "coverage").symlink_to(Path(coverage.__file__).parent)
    project = tmp_path / "project"
    project.mkdir()

    def run(*extra_path: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                "-I",
                "-S",
                "-c",
                probe,
                str(coverage_only),
                str(wheel.parent / "site"),
                *map(str, extra_path),
            ],
            cwd=project,
            capture_output=True,
            text=True,
            check=False,
            env=wheel_environment,
        )

    return run


def test_declared_command_without_babel_fails_with_a_sentence_naming_the_extra(
    run_declared_command: Callable[..., subprocess.CompletedProcess[str]],
) -> None:
    result = run_declared_command()

    assert result.returncode != 0
    assert MISSING_EXTRA in result.stderr


def test_declared_command_does_not_call_a_broken_babel_a_missing_extra(
    run_declared_command: Callable[..., subprocess.CompletedProcess[str]], tmp_path: Path
) -> None:
    broken = tmp_path / "broken"
    (broken / "babel").mkdir(parents=True)
    (broken / "babel" / "__init__.py").write_text("import a_dependency_babel_needs\n")

    result = run_declared_command(broken)

    assert result.returncode != 0
    assert "a_dependency_babel_needs" in result.stderr
    assert MISSING_EXTRA not in result.stderr


def test_wheel_holds_every_module_of_the_catalogs_package(installed_package: tuple[Path, Path]) -> None:
    wheel, _ = installed_package
    names = set(zipfile.ZipFile(wheel).namelist())
    modules = {path.name for path in (REPOSITORY / "src" / "design" / "catalogs").glob("*.py")}
    assert modules
    assert {f"design/catalogs/{name}" for name in modules} <= names


@pytest.mark.parametrize("member", ["design/words.py", "design/py.typed"], ids=["kit words module", "typed marker"])
def test_wheel_holds(installed_package: tuple[Path, Path], member: str) -> None:
    wheel, _ = installed_package
    assert member in zipfile.ZipFile(wheel).namelist()


def test_a_consumer_importing_the_kit_words_gets_no_missing_type_stubs_finding(
    installed_package: tuple[Path, Path], diagnostics: Callable[..., list[tuple[str, int, str]]], tmp_path: Path
) -> None:
    wheel, _ = installed_package
    consumer_environment = tmp_path / "consumer-venv"
    subprocess.run(["uv", "venv", str(consumer_environment)], check=True, capture_output=True)
    subprocess.run(
        ["uv", "pip", "install", "--python", str(consumer_environment), str(wheel)],
        check=True,
        capture_output=True,
    )

    findings = diagnostics(
        venv=consumer_environment, consumer="from design.words import text\n\nsentence = text('de', 'account.logOut')\n"
    )

    assert findings == []


@pytest.fixture
def kit_words_probe(
    installed_package: tuple[Path, Path], tmp_path: Path
) -> Callable[[str], subprocess.CompletedProcess[str]]:
    """Runs a snippet against the wheel's `design.words` alone; -S keeps Babel out of the import path."""
    wheel, _ = installed_package

    def run(snippet: str) -> subprocess.CompletedProcess[str]:
        probe = f"import json, sys; sys.path.insert(0, sys.argv[1]); from design import words; {snippet}"
        return subprocess.run(
            [sys.executable, "-I", "-S", "-c", probe, str(wheel.parent / "site")],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
        )

    return run


def test_kit_words_import_without_the_catalogs_extra_and_list_the_catalogs_languages(
    kit_words_probe: Callable[[str], subprocess.CompletedProcess[str]],
) -> None:
    result = kit_words_probe("print(json.dumps(sorted(words.LANGUAGES)))")

    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == sorted(path.stem for path in (REPOSITORY / "src" / "catalogs").glob("*.po"))


@pytest.mark.parametrize("key", ["account.logOut", "legalLinks.name"])
def test_kit_words_give_the_german_text_of_a_key(
    kit_words_probe: Callable[[str], subprocess.CompletedProcess[str]], key: str
) -> None:
    german = next(
        entry.text for entry in read_catalog(REPOSITORY / "src" / "catalogs" / "de.po").entries if entry.context == key
    )

    result = kit_words_probe(f"print(words.text('de', '{key}'))")

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == german


@pytest.mark.parametrize(
    ("language", "days", "sentence"),
    [
        ("de", 1, "merkt sich 1 Tag"),
        ("de", 30, "merkt sich 30 Tage"),
        ("en", 1, "remembers 1 day"),
        ("en", 30, "remembers 30 days"),
    ],
    ids=["german one day", "german several days", "english one day", "english several days"],
)
def test_kit_words_say_how_long_a_seated_agent_remembers(
    kit_words_probe: Callable[[str], subprocess.CompletedProcess[str]], language: str, days: int, sentence: str
) -> None:
    result = kit_words_probe(f"print(words.text('{language}', 'aiMark.keeps', count={days}))")

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == sentence


def test_kit_words_refuse_an_unknown_key(kit_words_probe: Callable[[str], subprocess.CompletedProcess[str]]) -> None:
    result = kit_words_probe("words.text('de', 'account.noSuchWord')")

    assert result.returncode != 0
    assert "KeyError" in result.stderr
    assert "account.noSuchWord" in result.stderr


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    @override
    def log_message(self, format: str, *args: object) -> None:
        """Serves without writing a line per request."""


@pytest.fixture
def wheel_url(installed_package: tuple[Path, Path]) -> Iterator[str]:
    """The built wheel on a local HTTP server, where a consumer's pin points to a release asset."""
    wheel, _ = installed_package
    handler = functools.partial(QuietHandler, directory=wheel.parent)
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        yield f"http://127.0.0.1:{server.server_port}/{wheel.name}"
        server.shutdown()
        thread.join()


@pytest.fixture
def install_pinned(
    installed_package: tuple[Path, Path], wheel_url: str, tmp_path: Path
) -> tuple[Callable[[str], subprocess.CompletedProcess[str]], str]:
    """Installs the wheel the way an app pins it: by URL with a `#sha256=` fragment."""
    wheel, _ = installed_package

    def install(sha256: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                "uv",
                "pip",
                "install",
                "--cache-dir",
                str(tmp_path / "cache"),
                "--target",
                str(tmp_path / "site"),
                f"overnightworks-design @ {wheel_url}#sha256={sha256}",
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    return install, hashlib.sha256(wheel.read_bytes()).hexdigest()


def test_install_by_url_with_the_wheels_hash_succeeds(
    install_pinned: tuple[Callable[[str], subprocess.CompletedProcess[str]], str],
) -> None:
    install, wheel_hash = install_pinned

    result = install(wheel_hash)

    assert result.returncode == 0, result.stderr


def test_install_by_url_with_another_hash_fails_naming_both_hashes(
    install_pinned: tuple[Callable[[str], subprocess.CompletedProcess[str]], str],
) -> None:
    install, wheel_hash = install_pinned
    wrong_hash = "0" * 64

    result = install(wrong_hash)

    assert result.returncode != 0
    assert wrong_hash in result.stderr
    assert wheel_hash in result.stderr


RENDER_PASS_DRIVE = """
import json, sys
sys.path.insert(0, sys.argv[1])
import coverage; coverage.process_startup()
from pathlib import Path
from playwright.sync_api import Error, sync_playwright
from design import testing

assert testing.__file__.startswith(sys.argv[1]), testing.__file__
fixture = Path(sys.argv[2])
outcomes = []
with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(viewport=testing.STANDARD_SIZES[1])
    for case in json.loads((fixture / "expected.json").read_text()):
        page.goto(f"{(fixture / 'fixture.html').as_uri()}?show={','.join(case['show'])}")
        options = case["options"]
        try:
            testing.assert_render_pass(
                page,
                language=options["language"],
                keys=options.get("keys", ()),
                root=options.get("root"),
                allow_overflow=options.get("allowOverflow", ()),
                allow_overflow_with_content=options.get("allowOverflowWithContent", ()),
                user_content=options.get("userContent", ()),
                words=options.get("words"),
            )
        except (AssertionError, Error) as error:
            outcomes.append(str(error))
        else:
            outcomes.append(None)
    browser.close()
print(json.dumps(outcomes))
"""


def test_the_wheels_render_pass_raises_on_the_fixture_page_the_text_the_tarballs_raises(
    installed_package: tuple[Path, Path], wheel_environment: dict[str, str]
) -> None:
    """LANG-8, LANG-29, LANG-30, LANG-31, LANG-32, LANG-33."""
    wheel, _ = installed_package
    fixture = REPOSITORY / "tests" / "e2e" / "render-pass"

    result = subprocess.run(
        [sys.executable, "-I", "-c", RENDER_PASS_DRIVE, str(wheel.parent / "site"), str(fixture)],
        capture_output=True,
        text=True,
        check=False,
        env=wheel_environment,
    )

    assert result.returncode == 0, result.stderr
    cases = json.loads((fixture / "expected.json").read_text())
    for case, outcome in zip(cases, json.loads(result.stdout), strict=True):
        if "error" in case:
            assert outcome == case["error"], case["name"]
        elif "usageError" in case:
            assert case["usageError"] in outcome, case["name"]
        else:
            assert outcome is None, case["name"]
