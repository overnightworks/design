import json
import re
import shutil
import subprocess
import tarfile
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from design.testing import STANDARD_SIZES

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

type ExportMap = str | dict[str, ExportMap]

REPOSITORY = Path(__file__).resolve().parent.parent.parent
STATIC = "src/design/static"
RENDER_PASS_SCRIPT = "src/design/render-pass.js"
INSTALL_SCRIPTS = {"preinstall", "install", "postinstall", "prepare"}
STORAGE_AND_NETWORK = (
    "localStorage",
    "sessionStorage",
    "indexedDB",
    "document.cookie",
    "fetch",
    "XMLHttpRequest",
    "sendBeacon",
    "WebSocket",
    "dataset.theme",
)
TSC_ARGUMENTS = [
    "--noEmit",
    "--strict",
    "--skipLibCheck",
    "--module",
    "esnext",
    "--moduleResolution",
    "bundler",
    "--target",
    "es2022",
    "--allowImportingTsExtensions",
    "--verbatimModuleSyntax",
    "consumer.ts",
]
SVELTE_TSCONFIG = json.dumps(
    {
        "compilerOptions": {
            "strict": True,
            "skipLibCheck": True,
            "noEmit": True,
            "module": "esnext",
            "moduleResolution": "bundler",
            "target": "es2022",
            "verbatimModuleSyntax": True,
            "allowImportingTsExtensions": True,
        },
        "include": ["*.svelte", "*.ts"],
    }
)
TSC_WITHOUT_TS_ENDINGS = [argument for argument in TSC_ARGUMENTS if argument != "--allowImportingTsExtensions"]


@pytest.fixture(scope="module")
def archive(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The package as pnpm packs it, before any consumer installs it."""
    root = tmp_path_factory.mktemp("npm")
    subprocess.run(
        ["pnpm", "pack", "--pack-destination", str(root)],
        cwd=REPOSITORY,
        check=True,
        capture_output=True,
    )
    (packed,) = root.glob("*.tgz")
    return packed


@pytest.fixture(scope="module")
def tarball(archive: Path) -> Path:
    """The package as a consumer gets it, read back from the tarball."""
    unpacked = archive.parent / "unpacked"
    with tarfile.open(archive) as opened:
        opened.extractall(unpacked, filter="data")
    return unpacked / "package"


class Consumer:
    """A project that installed the packed package, type-checked the way an app's compiler sees it."""

    def __init__(self, name: str, project: Path) -> None:
        self.name = name
        self.project = project

    def check(self, source: str, arguments: Sequence[str] = TSC_ARGUMENTS) -> None:
        (self.project / "consumer.ts").write_text(source)
        result = subprocess.run(
            [str(REPOSITORY / "node_modules/.bin/tsc"), *arguments],
            cwd=self.project,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stdout

    def run_node(self, source: str, *arguments: str) -> str:
        """Runs an ES module source in a plain Node process of the project; returns its output."""
        result = subprocess.run(
            ["node", "--input-type=module", "--eval", source, *arguments],
            cwd=self.project,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr
        return result.stdout

    def check_page(self, source: str) -> tuple[int, str]:
        """Type-check a Svelte page the way an app's svelte-check sees it; returns the exit status and the findings."""
        (self.project / "tsconfig.json").write_text(SVELTE_TSCONFIG)
        (self.project / "Page.svelte").write_text(source)
        result = subprocess.run(
            [
                str(REPOSITORY / "node_modules/.bin/svelte-check"),
                "--workspace",
                str(self.project),
                "--tsconfig",
                "tsconfig.json",
                "--output",
                "machine",
            ],
            cwd=self.project,
            capture_output=True,
            text=True,
        )
        return result.returncode, result.stdout


@pytest.fixture
def consumer(tarball: Path, tmp_path: Path) -> Consumer:
    name: str = json.loads((tarball / "package.json").read_text())["name"]
    modules = tmp_path / "node_modules"
    modules.mkdir()
    shutil.copytree(tarball, modules / name)
    (modules / "svelte").symlink_to(REPOSITORY / "node_modules/svelte")
    (modules / "@playwright").mkdir()
    (modules / "@playwright" / "test").symlink_to(REPOSITORY / "node_modules/@playwright/test")
    return Consumer(name, tmp_path)


def catalog_languages() -> list[str]:
    return sorted(path.stem for path in (REPOSITORY / "src" / "catalogs").glob("*.po"))


def kit_words_files() -> set[str]:
    """The generated words: the loader, the templates and one module with its declaration per catalog."""
    return {
        f"svelte-dist/{folder}/words/{stem}{ending}"
        for stem in ["index", "templates", *catalog_languages()]
        for folder, ending in (("src", ".js"), ("types", ".d.ts"))
    }


def component_files() -> set[str]:
    """What svelte-package builds from each non-test source of src/lib, with its declaration."""
    packed: set[str] = set()
    for source in (REPOSITORY / "src" / "lib").iterdir():
        if not source.is_file() or ".test." in source.name:
            continue
        if source.suffix == ".svelte":
            packed |= {f"svelte-dist/src/{source.name}", f"svelte-dist/types/{source.stem}.d.svelte.ts"}
        else:
            packed |= {f"svelte-dist/src/{source.stem}.js", f"svelte-dist/types/{source.stem}.d.ts"}
    return packed


def packed_files(package: Path) -> set[str]:
    return {path.relative_to(package).as_posix() for path in package.rglob("*") if path.is_file()}


def export_targets(exports: ExportMap) -> set[str]:
    """Every file an exports map names, through nested conditions."""
    if isinstance(exports, str):
        return {exports}
    return set[str]().union(*(export_targets(value) for value in exports.values()))


def test_tarball_holds_exactly_the_manifest_readme_licence_stylesheet_fonts_font_licences_and_component(
    tarball: Path, font_files: set[str], licences: set[str]
) -> None:
    expected = {"package.json", "README.md", "LICENSE", f"{STATIC}/design.css", RENDER_PASS_SCRIPT}
    expected |= component_files() | kit_words_files()
    expected |= {f"{STATIC}/fonts/{name}" for name in font_files | licences}
    assert packed_files(tarball) == expected


def test_every_export_target_is_a_packed_file(tarball: Path) -> None:
    exports = json.loads((tarball / "package.json").read_text())["exports"]
    assert exports
    for target in export_targets(exports):
        assert (tarball / target).is_file(), target


def test_every_url_in_the_packed_stylesheet_names_a_packed_font(
    tarball: Path, font_files: set[str], stylesheet_urls: Callable[[Path], list[str]]
) -> None:
    stylesheet = tarball / STATIC / "design.css"
    urls = stylesheet_urls(stylesheet)
    assert len(urls) == len(font_files)
    for url in urls:
        assert (stylesheet.parent / url).is_file(), url


def test_packed_stylesheet_is_byte_equal_to_the_source_stylesheet(tarball: Path) -> None:
    source = REPOSITORY / STATIC / "design.css"
    assert (tarball / STATIC / "design.css").read_bytes() == source.read_bytes()


def test_manifest_is_private_and_exports_the_component_with_types_and_the_stylesheet_as_design_css(
    tarball: Path,
) -> None:
    manifest = json.loads((tarball / "package.json").read_text())
    assert manifest["private"] is True
    exports = manifest["exports"]
    assert set(exports) == {".", "./design.css", "./words", "./testing"}
    assert set(exports["."]) == {"types", "svelte"}
    assert list(exports["./words"]) == ["types", "default"]
    assert list(exports["./testing"]) == ["types", "default"]
    assert exports["./design.css"] == f"./{STATIC}/design.css"


def test_package_version_equals_the_python_package_version(tarball: Path) -> None:
    python_version = tomllib.loads((REPOSITORY / "pyproject.toml").read_text())["project"]["version"]
    assert json.loads((tarball / "package.json").read_text())["version"] == python_version


def test_package_has_only_svelte_as_a_peer_and_no_install_scripts(tarball: Path) -> None:
    manifest = json.loads((tarball / "package.json").read_text())
    assert not {"dependencies", "optionalDependencies"} & manifest.keys()
    assert manifest["peerDependencies"].keys() == {"svelte"}
    assert not INSTALL_SCRIPTS & manifest.get("scripts", {}).keys()


def test_a_consumer_of_the_testing_helper_alone_installs_no_svelte_and_loads_it(archive: Path, tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        json.dumps({"private": True, "dependencies": {"overnightworks-design": f"file:{archive}"}})
    )
    install = subprocess.run(["pnpm", "install"], cwd=tmp_path, capture_output=True, text=True)
    assert install.returncode == 0, install.stderr
    installed = {path.name for path in (tmp_path / "node_modules/.pnpm").iterdir()}
    assert not {name for name in installed if name.startswith("svelte@")}
    assert not re.search(r"^  svelte@", (tmp_path / "pnpm-lock.yaml").read_text(), re.MULTILINE)
    Consumer("overnightworks-design", tmp_path).run_node("await import('overnightworks-design/testing')")


def test_shipped_components_use_no_light_dark_inline_style_or_style_directives_a_linked_stylesheet_cannot_serve(
    tarball: Path,
) -> None:
    components = sorted((tarball / "svelte-dist" / "src").glob("*.svelte"))
    assert components
    for component in components:
        source = component.read_text()
        assert "light-dark(" not in source, component.name
        assert "style=" not in source, component.name
        assert "style:" not in source, component.name


def test_shipped_components_neither_store_nor_fetch_nor_write_the_theme_which_the_app_owns(tarball: Path) -> None:
    components = sorted((tarball / "svelte-dist" / "src").glob("*.svelte"))
    assert components
    for component in components:
        source = component.read_text()
        for forbidden in STORAGE_AND_NETWORK:
            assert forbidden not in source, (component.name, forbidden)
        assert not re.search(r"setAttribute\([^)]*data-theme", source), component.name


PLAYWRIGHT_CONSUMER = """
import type { Frame, Page } from '@playwright/test';
import { assertRenderPass, standardSizes, type RenderPassOptions } from '{name}/testing';
export const options: RenderPassOptions = {
  language: 'de', keys: ['board.title'], root: '#view', allowOverflow: ['.stamp'], allowOverflowWithContent: ['.table'],
  userContent: ['.song'],
  words: { de: {
    'app.name': 'Skat', 'app.seats': { one: 'Ein Platz', other: '{count} Plätze' }, 'app.note': 'Nur wichtig',
  } } };
export const onPage = (page: Page): Promise<void> => assertRenderPass(page, options);
export const onFrame = (frame: Frame): Promise<void> => assertRenderPass(frame, options);
export const sizes: readonly { width: number; height: number }[] = standardSizes;
// @ts-expect-error the language is required
export const noLanguage = (page: Page) => assertRenderPass(page, {});
// @ts-expect-error a list of selectors, never the one selector
export const bareSelector: RenderPassOptions = { language: 'de', allowOverflow: '.stamp' };
// @ts-expect-error a list of selectors, never the one selector
export const bareSelectorWithContent: RenderPassOptions = { language: 'de', allowOverflowWithContent: '.table' };
// @ts-expect-error a word is a template, never a function
export const wordFunction: RenderPassOptions = { language: 'de', words: { de: { greeting: () => 'Hallo' } } };
"""


@pytest.mark.parametrize(
    ("source", "arguments"),
    [
        pytest.param(
            "import { type KitWords, type LegalLinksProps } from '{name}';\n"
            "declare const words: KitWords;\n"
            "const props: LegalLinksProps = { links: [{ label: 'Imprint', href: '/imprint' }], words };\n"
            "// @ts-expect-error links is required\n"
            "export const missing: LegalLinksProps = {};\n"
            "export { props };\n"
            "export const menuPlace: LegalLinksProps = { links: [], words, place: 'menu' };\n"
            "export const pageNewTab: LegalLinksProps = { links: [], words, place: 'page', newTab: true };\n"
            "export const defaultPlaceNewTab: LegalLinksProps = { links: [], words, newTab: true };\n"
            "// @ts-expect-error the menu place always opens a new tab\n"
            "export const menuNewTab: LegalLinksProps = { links: [], words, place: 'menu', newTab: true };\n",
            TSC_ARGUMENTS,
            id="legal links and its props type from the package root",
        ),
        pytest.param(
            "import type { LogOut, SignInState } from '{name}';\n"
            "export const callback: SignInState = { page: 'no-access', onLogOut: () => {}, logOutFailure: 'x' };\n"
            "export const action: SignInState = { page: 'no-access', logOutAction: '/logout' };\n"
            "export const shared: LogOut = { logOutAction: '/logout' };\n"
            "export const none: SignInState = { page: 'no-access' };\n"
            "// @ts-expect-error a failure text needs the callback form\n"
            "export const failureWithoutForm: SignInState = { page: 'no-access', logOutFailure: 'x' };\n"
            "// @ts-expect-error both forms\n"
            "export const both: SignInState = { page: 'no-access', onLogOut: () => {}, logOutAction: '/logout' };\n"
            "// @ts-expect-error a failure text belongs to the callback form\n"
            "export const mixed: SignInState = { page: 'no-access', logOutAction: '/logout', logOutFailure: "
            "'x' };\n",
            TSC_ARGUMENTS,
            id="the no-access state at most one log-out form",
        ),
        pytest.param(
            "import type { KitWords, SignInPageProps } from '{name}';\n"
            "declare const words: KitWords;\n"
            "export const starting: SignInPageProps = {\n"
            "  appName: 'A', state: { page: 'signed-out', signInHref: '/in', onSignIn: () => {}, "
            "unfinished: true },\n"
            "  legalLinks: [], words,\n"
            "};\n"
            "export const waiting: SignInPageProps = {\n"
            "  appName: 'A', state: { page: 'signing-in', tabHref: '/t' }, legalLinks: [], words,\n"
            "};\n"
            "export const waitingWithoutLink: SignInPageProps = {\n"
            "  appName: 'A',\n"
            "  // @ts-expect-error signing-in needs tabHref\n"
            "  state: { page: 'signing-in' },\n"
            "  legalLinks: [], words,\n"
            "};\n"
            "export const waitingWithSignInHref: SignInPageProps = {\n"
            "  appName: 'A',\n"
            "  // @ts-expect-error signing-in refuses signInHref\n"
            "  state: { page: 'signing-in', tabHref: '/t', signInHref: '/in' },\n"
            "  legalLinks: [], words,\n"
            "};\n"
            "const frame = { appName: 'A', legalLinks: [], words };\n"
            "export const blocked: SignInPageProps = { ...frame, state: { page: 'window-blocked', tabHref: "
            "'/t' } };\n"
            "// @ts-expect-error window-blocked needs tabHref\n"
            "export const blockedWithoutLink: SignInPageProps = { ...frame, state: { page: 'window-blocked' } };\n"
            "export const blockedWithSignInHref: SignInPageProps = {\n"
            "  // @ts-expect-error window-blocked refuses signInHref\n"
            "  ...frame, state: { page: 'window-blocked', tabHref: '/t', signInHref: '/in' },\n"
            "};\n"
            "export const failedWithHandler: SignInPageProps = {\n"
            "  appName: 'A',\n"
            "  // @ts-expect-error onSignIn exists only on signed-out\n"
            "  state: { page: 'login-failed', signInHref: '/in', onSignIn: () => {} },\n"
            "  legalLinks: [], words,\n"
            "};\n"
            "export const failedUnfinished: SignInPageProps = {\n"
            "  appName: 'A',\n"
            "  // @ts-expect-error unfinished exists only on signed-out\n"
            "  state: { page: 'login-failed', signInHref: '/in', unfinished: true },\n"
            "  legalLinks: [], words,\n"
            "};\n",
            TSC_ARGUMENTS,
            id="each sign-in state only its own props",
        ),
        pytest.param(
            "import { type AccountMenuProps, type KitWords, type ThemeChoice } from '{name}';\n"
            "declare const words: KitWords;\n"
            "const common = {\n"
            "  name: 'F', accountHref: '/a', onAccountOpen: () => {}, appRows: [], legalLinks: [], words,\n"
            "};\n"
            "export const callback: AccountMenuProps = { ...common, onLogOut: () => {}, logOutFailure: 'x' };\n"
            "export const action: AccountMenuProps = { ...common, logOutAction: '/logout' };\n"
            "export const choice: ThemeChoice = 'follow-system';\n"
            "export const themed: AccountMenuProps = { ...common, logOutAction: '/l', "
            "theme: { choice: 'dark', onChange: (next: ThemeChoice) => void next } };\n"
            "export const row: AccountMenuProps = { ...common, logOutAction: '/l', "
            "appRows: [{ label: 'S', onSelect: () => {} }] };\n"
            "// @ts-expect-error a choice without its callback\n"
            "export const silent: AccountMenuProps = { ...common, logOutAction: '/l', theme: { choice: "
            "'dark' } };\n"
            "// @ts-expect-error an app row that still carries icon\n"
            "export const rowWithIcon: AccountMenuProps = { ...common, logOutAction: '/l', "
            "appRows: [{ label: 'S', icon: 'settings', onSelect: () => {} }] };\n"
            "// @ts-expect-error neither log-out form\n"
            "export const neither: AccountMenuProps = { ...common };\n"
            "// @ts-expect-error both log-out forms\n"
            "export const both: AccountMenuProps = { ...common, onLogOut: () => {}, logOutAction: '/l' };\n"
            "// @ts-expect-error a failure text belongs to the callback form\n"
            "export const mixed: AccountMenuProps = { ...common, logOutAction: '/l', logOutFailure: 'x' };\n",
            TSC_ARGUMENTS,
            id="the account menu one log-out form and a typed theme choice",
        ),
        pytest.param(
            "// @ts-expect-error the package exports no such type\nimport type { AccountMenuWords } from '{name}';\n",
            TSC_ARGUMENTS,
            id="no per-component words type at the package root",
        ),
        pytest.param(
            "import { loadKitWords, type KitLanguage, type KitWords } from '{name}';\n"
            "export const loaded: (language: KitLanguage) => Promise<KitWords> = loadKitWords;\n",
            TSC_ARGUMENTS,
            id="the kit words loader and both types from the package root",
        ),
        pytest.param(
            "import { loadKitWords, type KitLanguage, type KitWords } from '{name}/words';\n"
            "export const loaded: (language: KitLanguage) => Promise<KitWords> = loadKitWords;\n"
            "// @ts-expect-error the kit ships no pl words\n"
            "export const polish = loadKitWords('pl');\n",
            TSC_WITHOUT_TS_ENDINGS,
            id="the kit words from the words export without ts import endings",
        ),
        pytest.param(
            PLAYWRIGHT_CONSUMER,
            TSC_ARGUMENTS,
            id="the render pass on a playwright page and frame naming the language",
        ),
        pytest.param(
            "import { loadKitWords } from '{name}';\n"
            "// @ts-expect-error the kit ships no pl words\n"
            "export const polish = loadKitWords('pl');\n",
            TSC_ARGUMENTS,
            id="no kit words for a language the kit lacks",
        ),
        pytest.param(
            "import type { KitLanguage } from '{name}';\n"
            f"export const covered = [{', '.join(map(repr, catalog_languages()))}] "
            "as const satisfies readonly KitLanguage[];\n"
            "// @ts-expect-error the kit lacks pl\n"
            "export const lacking = ['de', 'pl'] as const satisfies readonly KitLanguage[];\n",
            TSC_ARGUMENTS,
            id="a list of the kit languages satisfying kit language",
        ),
        pytest.param(
            "import { AiMark } from '{name}';\nexport const component: typeof AiMark = AiMark;\n",
            TSC_ARGUMENTS,
            id="the ai mark from the package root",
        ),
        pytest.param(
            "import type { AgentRow } from '{name}';\n"
            "export const ended: AgentRow = "
            "{ key: 'k', name: 'N', state: 'ended', outcome: 'busy', callsAgain: true };\n"
            "// @ts-expect-error an ended row names its outcome\n"
            "export const unnamedOutcome: AgentRow = { key: 'k', name: 'N', state: 'ended', callsAgain: true };\n"
            "// @ts-expect-error an ended row says whether it calls again\n"
            "export const unsaidCallsAgain: AgentRow = { key: 'k', name: 'N', state: 'ended', outcome: 'busy' };\n"
            "// @ts-expect-error only an ended row has an outcome\n"
            "export const strayOutcome: AgentRow = { key: 'k', name: 'N', state: 'here', outcome: 'busy' };\n",
            TSC_ARGUMENTS,
            id="an agent row its outcome and callsAgain only in the ended state",
        ),
        pytest.param(
            "import { type HelperChatProps, type HelperHistory, type HelperMessage, type KitWords } from '{name}';\n"
            "declare const words: KitWords;\n"
            "interface AppMessage extends HelperMessage { readonly id: string }\n"
            "export const own: HelperChatProps<AppMessage> = {\n"
            "  messages: [{ role: 'user', text: 't', id: 'a' }], running: false, history: { state: 'ready' },\n"
            "  helperName: 'M', emptyHint: '', placeholder: '', draft: '',\n"
            "  onDraft: (draft: string, caret: number) => void caret, onSend: (text: string) => void text, words,\n"
            "};\n"
            "// @ts-expect-error a failed history names its failure\n"
            "export const nameless: HelperHistory = { state: 'failed' };\n",
            TSC_ARGUMENTS,
            id="the helper message extended and a failed history its failure",
        ),
        pytest.param(
            "import type { HelperChatProps, HelperMessage, HelperPick, KitWords } from '{name}';\n"
            "import type { Snippet } from 'svelte';\n"
            "declare const words: KitWords;\n"
            "declare const option: Snippet<[string]>;\n"
            "const chat = { messages: [], running: false, history: { state: 'ready' }, helperName: 'M', "
            "emptyHint: '', "
            "placeholder: '', draft: '', onDraft: (draft: string, caret: number) => void caret, "
            "onSend: (text: string) => void text, words } as const;\n"
            "const pick: HelperPick = { label: 'People', open: true, keys: ['a'], active: undefined, option, "
            "empty: 'None', onPick: (key: string) => void key, onDismiss: () => {} };\n"
            "export const offering: HelperChatProps<HelperMessage> = { ...chat, composerPick: pick };\n"
            "// @ts-expect-error a pick list names its dismissal\n"
            "export const keepsOpen: HelperPick = { ...pick, onDismiss: undefined };\n"
            "// @ts-expect-error the active key is a key, never a position\n"
            "export const byPosition: HelperPick = { ...pick, active: 0 };\n"
            "// @ts-expect-error the render slot is replaced by the pick contract\n"
            "export const oldSlot: HelperChatProps<HelperMessage> = { ...chat, composerPopup: option };\n",
            TSC_ARGUMENTS,
            id="a pick list through the exported pick contract",
        ),
        pytest.param(
            "import type { AgentControlProps, EarMarkProps, HearingSwitchProps, HelperChatProps, HelperMessage, "
            "KitWords } from '{name}';\n"
            "declare const words: KitWords;\n"
            "const control = { onCall: (key: string) => void key, rows: [], words };\n"
            "export const withoutSendAway: AgentControlProps = control;\n"
            "// @ts-expect-error the rows are required\n"
            "export const noRows: AgentControlProps = { onCall: control.onCall, words };\n"
            "// @ts-expect-error full is a boolean\n"
            "export const fullWord: AgentControlProps = { ...control, full: 'yes' };\n"
            "const hearing = { kind: 'hear', on: true, agent: 'Mozart', onChange: (on: boolean) => void on, "
            "words } as const;\n"
            "export const hear: HearingSwitchProps = hearing;\n"
            "export const notHearing: HearingSwitchProps = { ...hearing, notHearingReason: 'busy' };\n"
            "// @ts-expect-error the switch is named after its agent\n"
            "export const unnamed: HearingSwitchProps = { kind: 'hear', on: true, onChange: "
            "hearing.onChange, words };\n"
            "// @ts-expect-error an off switch has no reason\n"
            "export const offWithReason: HearingSwitchProps = { ...hearing, on: false, notHearingReason: "
            "'busy' };\n"
            "// @ts-expect-error only the hear switch can be not hearing\n"
            "export const listenWithReason: HearingSwitchProps = { ...hearing, kind: 'listen', "
            "notHearingReason: 'busy' };\n"
            "// @ts-expect-error the switch is controlled: on is required\n"
            "export const uncontrolled: HearingSwitchProps = { kind: 'hear', agent: 'Mozart', "
            "onChange: hearing.onChange, words };\n"
            "// @ts-expect-error a press reports a boolean\n"
            "export const wrongReport: HearingSwitchProps = { ...hearing, onChange: (on: string) => void on };\n"
            "export const own: EarMarkProps = { agent: 'Mozart', words };\n"
            "export const compactNotHearing: EarMarkProps = { agent: 'Mozart', compact: true, "
            "notHearingReason: 'busy', words };\n"
            "// @ts-expect-error the reason is a string\n"
            "export const wrongReason: EarMarkProps = { agent: 'Mozart', notHearingReason: 1, words };\n"
            "// @ts-expect-error the agent's name is required\n"
            "export const nameless: EarMarkProps = { words };\n"
            "// @ts-expect-error person is a string or absent\n"
            "export const wrongPerson: EarMarkProps = { agent: 'Mozart', person: 1, words };\n"
            "export const seeing: EarMarkProps = { agent: 'Mozart', kind: 'see', words };\n"
            "export const hearingAndSeeing: EarMarkProps = { agent: 'Mozart', kind: 'hearAndSee', "
            "notHearingReason: 'busy', words };\n"
            "declare const record: { kind: 'see' } | { kind: 'hear' | 'hearAndSee'; "
            "notHearingReason: string | undefined };\n"
            "export const spread: EarMarkProps = { agent: 'Mozart', words, ...record };\n"
            "// @ts-expect-error only a mark that hears can be not hearing\n"
            "export const seeingWithReason: EarMarkProps = { agent: 'Mozart', kind: 'see', "
            "notHearingReason: 'busy', words };\n"
            "const chat = { messages: [], running: false, history: { state: 'ready' }, helperName: 'M', "
            "emptyHint: '', "
            "placeholder: '', draft: '', onDraft: (draft: string, caret: number) => void caret, "
            "onSend: (text: string) => void text, words } as const;\n"
            "export const props: HelperChatProps<HelperMessage> = chat;\n"
            "// @ts-expect-error the draft is required\n"
            "export const noDraft: HelperChatProps<HelperMessage> = { ...chat, draft: undefined };\n"
            "// @ts-expect-error send reports a string\n"
            "export const wrongSend: HelperChatProps<HelperMessage> = { ...chat, onSend: (text: number) => "
            "void text };\n",
            TSC_ARGUMENTS,
            id="the agent components requiring what a consumer cannot loosen",
        ),
    ],
)
def test_a_consumer_type_checks_the_contract_the_package_gives_it(
    consumer: Consumer, source: str, arguments: list[str]
) -> None:
    """LANG-19."""
    consumer.check(source.replace("{name}", consumer.name), arguments)


COMPONENT_PROPS = {
    "AccountMenu": (
        "{ name: 'F', accountHref: '/a', onAccountOpen: () => {}, appRows: [], legalLinks: [], logOutAction: '/l'"
    ),
    "SignInPage": "{ appName: 'A', state: { page: 'signed-out', signInHref: '/in' }, legalLinks: []",
    "AgentControl": "{ rows: [], onCall: (key: string) => void key",
    "HearingSwitch": "{ kind: 'hear', on: true, agent: 'Mozart', onChange: (on: boolean) => void on",
    "EarMark": "{ agent: 'Mozart'",
    "HelperChat": (
        "{ messages: [], running: false, history: { state: 'ready' }, helperName: 'M', emptyHint: '', placeholder: '', "
        "draft: '', onDraft: (draft: string, caret: number) => void caret, onSend: (text: string) => void text"
    ),
    "LegalLinks": "{ links: []",
    "TurnState": "{ outcome: undefined",
}


@pytest.mark.parametrize("component", COMPONENT_PROPS)
def test_a_consumer_imports_each_component_and_its_props_type_and_fails_its_type_check_without_the_words(
    consumer: Consumer, component: str
) -> None:
    props = COMPONENT_PROPS[component]
    consumer.check(
        f"import {{ {component}, type {component}Props, type KitWords }} from '{consumer.name}';\n"
        "import type { ComponentProps } from 'svelte';\n"
        f"type Props = ComponentProps<typeof {component}>;\n"
        "declare const words: KitWords;\n"
        f"export const worded: Props = {props}, words }};\n"
        f"export const overridden: Props = {props}, words: {{ ...words, 'account.logOut': 'Exit' }} }};\n"
        "// @ts-expect-error the words are required\n"
        f"export const unworded: Props = {props} }};\n"
        "// @ts-expect-error the words are not optional\n"
        f"export const undefinedWords: Props = {props}, words: undefined }};\n"
    )


def test_a_plain_node_process_loads_every_kit_word_in_every_kit_language_from_the_words_export(
    consumer: Consumer,
) -> None:
    """LANG-3."""
    output = consumer.run_node(
        f"import {{ loadKitWords }} from '{consumer.name}/words';"
        f"import {{ sourceLanguage }} from './node_modules/{consumer.name}/svelte-dist/src/words/index.js';"
        "const keys = {};"
        "for (const language of process.argv.slice(1)) keys[language] = Object.keys(await loadKitWords(language));"
        "process.stdout.write(JSON.stringify({ sourceLanguage, keys }));",
        *catalog_languages(),
    )
    shipped = json.loads(output)
    keys = shipped["keys"]
    assert sorted(keys) == catalog_languages()
    for language, loaded in keys.items():
        assert sorted(loaded) == sorted(keys[shipped["sourceLanguage"]]), language
        for key in ("signIn.logIn", "signIn.noAccess", "signIn.logOut", "account.logOut"):
            assert key in loaded, (language, key)


def test_the_testing_export_runs_the_packed_script_through_the_private_import_the_build_leaves_alone(
    tarball: Path, consumer: Consumer
) -> None:
    manifest = json.loads((tarball / "package.json").read_text())
    (name,) = manifest["imports"]
    shipped = (tarball / "svelte-dist" / "src" / "testing.js").read_text()
    assert f"import.meta.resolve('{name}')" in shipped
    assert (tarball / RENDER_PASS_SCRIPT).read_bytes() == (REPOSITORY / RENDER_PASS_SCRIPT).read_bytes()
    assert "render-pass" not in (tarball / "svelte-dist" / "types" / "testing.d.ts").read_text()

    output = consumer.run_node(
        f"import {{ assertRenderPass }} from '{consumer.name}/testing';"
        "const asked = [];"
        "const page = { evaluate: async (expression) => { asked.push(expression); return []; } };"
        "await assertRenderPass(page, { language: 'de' });"
        "process.stdout.write(JSON.stringify(asked));"
    )
    (expression,) = json.loads(output)
    assert (REPOSITORY / RENDER_PASS_SCRIPT).read_text().replace("export default ", "") in expression


def test_the_standard_sizes_of_the_two_packages_are_equal(consumer: Consumer) -> None:
    output = consumer.run_node(
        f"import {{ standardSizes }} from '{consumer.name}/testing';"
        "process.stdout.write(JSON.stringify(standardSizes));"
    )
    assert json.loads(output) == [dict(size) for size in STANDARD_SIZES]


def test_the_testing_export_ships_the_render_pass_and_its_sizes_as_the_one_test_helper(consumer: Consumer) -> None:
    """LANG-8."""
    output = consumer.run_node(
        f"import * as testing from '{consumer.name}/testing';"
        "process.stdout.write(JSON.stringify(Object.keys(testing).sort()));"
    )
    assert json.loads(output) == ["assertRenderPass", "standardSizes"]


MARKED_PAGE = """<script lang="ts">
  import { Marked } from '%s';
  const note: readonly (string | { readonly marker: "strong" | "link"; readonly text: string })[] = [];
  const snippets = { strong, link, code };
</script>
{#snippet strong({ text }: { text: string })}<strong>{text}</strong>{/snippet}
{#snippet link({ text }: { text: string })}<a href="/more">{text}</a>{/snippet}
{#snippet code({ text }: { text: string })}<code>{text}</code>{/snippet}
{#snippet plain(text: string)}<b>{text}</b>{/snippet}
%s
"""


def test_a_consumer_page_renders_a_marked_sentence_and_an_unused_snippet_in_a_variable_is_harmless(
    consumer: Consumer,
) -> None:
    status, findings = consumer.check_page(
        MARKED_PAGE
        % (
            consumer.name,
            "<Marked parts={note} marked={{ strong, link }} />\n<Marked parts={note} marked={snippets} />",
        )
    )
    assert status == 0, findings


@pytest.mark.parametrize(
    ("markup", "finding"),
    [
        pytest.param(
            "<Marked parts={note} marked={{ strong }} />", "Property 'link' is missing", id="a missing snippet"
        ),
        pytest.param("<Marked parts={note} marked={{}} />", "is missing the following properties", id="no snippets"),
        pytest.param(
            "<Marked parts={note} marked={{ strong, link, code }} />",
            "'code' does not exist",
            id="a snippet for a marker the sentence lacks",
        ),
        pytest.param(
            "<Marked parts={note} marked={{ strong, link: plain }} />",
            "is not assignable to type 'string'",
            id="a snippet taking a string",
        ),
        pytest.param("<Marked marked={{ strong, link }} />", "Property 'parts' is missing", id="no parts"),
    ],
)
def test_a_consumer_page_with_a_missing_or_an_unused_snippet_in_place_fails_its_type_check(
    consumer: Consumer, markup: str, finding: str
) -> None:
    status, findings = consumer.check_page(MARKED_PAGE % (consumer.name, markup))
    assert status != 0
    assert "Page.svelte" in findings
    assert finding in findings
