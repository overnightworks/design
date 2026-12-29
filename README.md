# design

The family look that overnightworks products share (tokens, fonts, the heading
rule, four classes and ten Svelte components), for the engineers of those products.

## Quick start

Distribution is a GitHub release. It carries:

- the wheel `overnightworks_design-<version>-py3-none-any.whl` (import `design`):
  `design/static/design.css` and `design/static/fonts/`, the command
  `design-catalogs` and the kit's Python words, typed for type checkers
  (PEP 561, `design/py.typed`);
- `overnightworks-design-<version>.tgz`: the same stylesheet and fonts, plus the
  [components](#components) and the kit's words per language. It is the only npm
  distribution, and `svelte` ^5.20 is its only, optional peer dependency: an app
  that takes only `overnightworks-design/testing` installs no Svelte, while a
  Svelte app is warned when its `svelte` is out of range;
- `design-<version>-tokens.txt`: the sorted custom-property names `design.css`
  defines.

An app with a `uv.lock` takes the Python side by the release's git tag, and by
that alone: Dependabot cannot read the wheel's address in a `uv.lock`, and its
whole uv job then fails. The app names `overnightworks-design` bare where it
depends on it and pins the tag once:

```toml
[project]
dependencies = ["overnightworks-design"]

[tool.uv.sources]
overnightworks-design = { git = "https://github.com/overnightworks/design", tag = "v<version>" }
```

An app that runs the generator takes the extra `catalogs` in its dev group under
the same source, as [Languages](docs/languages.md#taking-it) shows.

platform, which copies the wheel's stylesheet and fonts into its Keycloak themes
and legal pages without a `uv.lock`, pins the wheel by URL with its sha256,
which the release notes give:

```
https://github.com/overnightworks/design/releases/download/v<version>/overnightworks_design-<version>-py3-none-any.whl#sha256=<sha256>
```

A SvelteKit app pins the tarball by URL. The lockfile entry carries the
tarball's `sha512-` integrity: pnpm 12 refuses an entry without it at every
install, frozen or not (`ERR_PNPM_MISSING_TARBALL_INTEGRITY`), and fails on a
mismatch ([pnpm 11.4.0](https://github.com/pnpm/pnpm/releases/tag/v11.4.0)).
Compare the lockfile's value with the one at the top of the release notes, or
enter that one:

```
https://github.com/overnightworks/design/releases/download/v<version>/overnightworks-design-<version>.tgz
```

Then `import 'overnightworks-design/design.css'` and
`import { SignInPage } from 'overnightworks-design'`.

## Components

Each component's props and behaviour are documented in
[`src/lib/types.ts`](src/lib/types.ts); its words and what it leaves to the app
are in the [stylesheet reference](docs/stylesheet.md). The app owns the trigger,
the popover, the network and every decision about its product.

| Component | What it draws |
| --- | --- |
| `SignInPage` | the sign-in page in its five states: signed out, signing in (in a separate window), window blocked, login failed and no access |
| `AccountMenu` | the account panel for an app's popover |
| `LegalLinks` | the legal row, which `SignInPage` and `AccountMenu` draw themselves; for a page without the account menu |
| `AgentControl` | the panel of rows with which a person calls an agent into a place and asks it to leave |
| `HearingSwitch` | one chip with a switch for an agent's hearing or sight (`hear`, `listen`, `see`), drawn on a video |
| `EarMark` | the mark with the agent's name that shows an agent hears a person, may see them or both, drawn on a video |
| `TurnState` | the muted mark and word for the reason an agent's turns do not answer; nothing without an outcome |
| `HelperChat` | the conversation with an app's helper agent, from props alone |
| `Marked` | the list of parts of a marked sentence, in place and with no element of its own |
| `AiMark` | the "AI" pill before an agent's name; it takes no props and shows the kit's `aiMark.label` in every language, which an app's test reads by that key (`loadKitWords` or `design.words.text`) |

The kit's words also hold `aiMark.keeps`, how many days a seated agent remembers (`words["aiMark.keeps"](days)` after `loadKitWords`, or `design.words.text(language, "aiMark.keeps", count=days)`). The app places the sentence, and shows none for an accept without a keep period.

Every component except `Marked` and `AiMark` takes the kit's words as the required
prop `words`, loaded with `loadKitWords` for the page's language; none holds an
English default or reads a language. [Languages](docs/languages.md#the-kits-words-in-an-app)
shows how an app loads them.

```svelte
<SignInPage
	appName="Hallucinai"
	state={{ page: 'signed-out', signInHref }}
	{legalLinks}
	words={kitWords}
/>
```

`Marked` renders a sentence that `design-catalogs` generated with a marked part;
the app gives one snippet per marker name:

```svelte
<script lang="ts">
  import { Marked } from 'overnightworks-design';
  import { words } from './words/de';

  const parts = words['retention.archiveConfirm']({ count: 3, deleted: '2' });
</script>

{#snippet strong({ text }: { text: string })}<strong>{text}</strong>{/snippet}
{#snippet help({ text }: { text: string })}<a href="/help">{text}</a>{/snippet}

<p><Marked {parts} marked={{ strong, help }} /></p>
```

## Catalogs

`design-catalogs` turns an app's gettext catalogs into typed TypeScript and
Python modules, so that a further language means adding a catalog file, not
changing code. It is in the wheel only, behind the extra `catalogs` (which
requires `po`, the extra that carries Babel); an app that takes the wheel for
`design.css` gets no Babel. `design-catalogs --check` gates the modules in the
app's lint and CI, and `--sync` brings the translations in line with the source.
The pins, the commands, the declaration table, the generated modules and the
rules `--check` holds are in [Languages](docs/languages.md#using-the-generator).

`design.catalogs` also has two pure functions, `catalog_directory` and
`parse_catalog`, for a tool that reads catalogs exactly as the command does;
[Languages](docs/languages.md#reading-catalogs-from-python) gives their contracts.

## Render pass

`overnightworks-design/testing` (`assertRenderPass`, `standardSizes`) and `design.testing`
(`assert_render_pass`, `STANDARD_SIZES`) are the one test helper the kit ships: the render
pass of [Languages](docs/languages.md#tests-and-checks), run in the page by one script that
both packages carry, over a Playwright `Page` or `Frame` (the sync API in Python). Both raise
the same text, one error that lists every finding with its place. Beside `language`, `keys`,
`root` and the regions that may overflow, an app passes its generated words (`words`: its
`templates`, written where its declaration sets `templates = true`, or its `WORDS`) and the
regions that hold user content (`userContent`, `user_content`), so that text left in another
language is found. It is versioned with the
kit, and every new kind of finding is a breaking release whose notes give the upgrade steps.
The script's branches are counted in the browser, as `docs/ARCHITECTURE.md` says.

## Documentation

- [Vision](docs/VISION.md): what design is for and what it is not.
- [Stylesheet reference](docs/stylesheet.md): the classes, tokens, wording and
  the markup of the legal row and the sign-in card.
- [Architecture](docs/ARCHITECTURE.md): the parts, the trust and the proof.
- [Languages](docs/languages.md): the fleet standard for building apps so that a
  further language needs no code change, and the generator's use.

## Release

A release is dispatched with the version alone and passes quality's release gate
before it builds the wheel and the tarball, tags `main` and attaches both and the
token list to a GitHub release. The release notes carry the tag line and the
hashes for the pins.
The dispatch command and the repository's targeted checks are in
[AGENTS.md](AGENTS.md).

## Licence

[MIT](LICENSE). The fonts keep their OFL licences, shipped beside them.
