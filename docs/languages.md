# Languages

The standard by which every app is built so that a further language is added without a
rebuild. Read it when you cut an app's epic for it, build against it or judge an app's
conformance. A rule is cited by its ID, such as `LANG-9`.

This document is a requirement. A rule with an ID under **Ruled** is the operator's ruling.
The rules under **Proposed** are this document's proposals without IDs, judged by plan review.

**Done** means a further language is a new catalog file and its translations. No code changes.
Around the app it also takes the kit's words for that language, the identity provider's
locale and the legal reading versions: configuration and texts, not code.

## Scope and owners

- **Covered:** every app with a user-facing surface (skat, hopin, songmaker, presentator) and
  the kit (design) for its components' words.
- **design** owns this standard and the generator.
- **webauth** owns handing the account's language to the app and the language resolver.
- **quality** owns the check rule that enforces it.
- **platform** owns the legal pages and the identity provider's locales and pages.

## How the parts meet

```mermaid
flowchart LR
  source["German catalog (source)"] -- translation --> other["one catalog per further language"]
  source --> gen[generator]
  other --> gen
  gen --> module[typed message module]
  module --> page[page in the browser]
  server["server: tokens and data"] --> page
  account["account locale (identity provider)"] --> resolver["resolver (webauth)"]
  header[Accept-Language] --> resolver
  default[app default] --> resolver
  resolver -- html lang --> page
```

## Requirements

### Ruled

Ruled by the operator.

- LANG-1: Each language has one gettext catalog. A generated, typed message
  module is the only way a page reads a text. The server sends message tokens. Checks hold
  all of it.
- LANG-2 (retired). webauth's host contract holds the order and the hand-over (LANGUAGE-04, LANGUAGE-13, LANGUAGE-17); "Ruled rules held by review" holds sentence 3.
- LANG-3: The kit ships its components' words in every language, the sign-in
  page, the no-access page and the account menu's log-out included.
- LANG-4 (retired). "Ruled rules held by review" holds it.
- LANG-5 (retired). "Ruled rules held by review" holds it.
- LANG-6: A model writes each translation once from
  the German source, to the best of its knowledge. No human review is a condition, and no
  check blocks a build for a missing sign-off. A correction comes later as an ordinary
  change. A check fails when a translation is older than its source.
- LANG-7 (retired). "Ruled rules held by review" holds it.
- LANG-8: No translation tool. The render pass (`overnightworks-design/testing`,
  `design.testing`) is the one test helper design ships; every other test helper stays
  excluded.
- LANG-9: A catalog key is a neutral identifier that names what the text is for, never the
  sentence: one namespace level, the surface, then a camelCase name (`table.seatFree`). A
  text on two surfaces gets two keys: that means words that merely coincide in the source
  language. A destination's own name (a settings section, a room) is one text owned by the
  destination and gets one key, read wherever the app points to it, as a label as is or as a
  gap value of a whole sentence. Where a language needs another form of the name on one
  surface, that surface gets its own key. The kit's words never enter an app catalog.
  Renaming a key changes every catalog. Rejected: flat keys, which collide at a thousand texts. A value
  is a whole sentence, never assembled from fragments: where it varies, it names its gaps
  (`{name}`), and the typed module types each gap; a part the page sets apart is marked inside
  the sentence (LANG-25). An entry of a plural family adds a dot and
  its CLDR plural category (`table.seats.one`); a family's key is its entries' `msgctxt`
  without the category, and a plain key equal to a family's key fails the check.
- LANG-10: A language is whole or absent. A key missing from a catalog fails the check;
  no text falls back to another language one by one.
- LANG-11: Numbers, dates, lists and plural forms go through the browser's `Intl` with the
  page's language. A page without script holds no number, date or list. Its plural families
  are chosen by a plural function that the generator writes into the Python module at build
  time from Babel's CLDR rules, for whole-number counts, so no server needs Babel at runtime.
  A plural is a family of whole sentences, one per CLDR plural category (`.one`, `.other`).
  One form for the fleet. Rejected: gettext plural forms, which restate rules the CLDR data
  already holds; ICU MessageFormat, a second syntax inside gettext with no maintained Python
  parser for the generator. A catalog's key set equals the source's, except that a plural
  family holds exactly the categories its own language needs (CLDR plural categories, read
  through Babel, and `other`); a catalog in a language Babel has no rules for fails the check
  only where a plural family needs the categories, and the message names the catalog file.
  Every entry of a family carries the same gaps, except that a category's sentence may leave
  out `{count}` (`Ein Platz frei` beside `{count} Plätze frei`).

  A gap is a plain identifier in braces, `{name}`; `__proto__` is refused, because in an
  object literal it sets the prototype instead of a value. A literal brace is written `{{` or
  `}}`, and the module holds the single brace. A gap named `count` takes a number and is
  formatted with `Intl.NumberFormat` of the module's language; every other gap takes a string.
  A text with gaps is a function of one gaps object, `words["chat.greeting"]({ name, count })`.
  A family is one function `(count: number, gaps) => string`, called `words["table.seats"](3,
  { name })`: the count is its own argument, so the number that chooses the sentence is the
  number it shows, and the gaps object stands only where the family has a gap besides
  `count`. The module holds one `Intl.PluralRules` of its language and chooses the sentence by
  `select(count)`; a category the family lacks falls to `other`. The token and the TypeScript key
  of a family are its key. A module that adds, renames or drops a gap, or
  lacks a key, fails the type check against the source's module; the generator's check refuses
  the same before it writes one. The count is the exception: a family's `count` is its argument,
  not a gap of the type, so a category's sentence may leave out `{count}`, in the source and in a
  translation, and both the type check and the catalog check accept it; the catalog check
  refuses any other gap that is dropped or added.

  In the Python module `text(language, key, /, **gaps)` fills the gaps of a plain key, reads
  `{{` and `}}` as single braces and raises on a missing or an unknown gap. A family is named
  by its family key, `text(language, "table.seats", count=3, **gaps)`:
  `plural_category(language, count)` chooses the sentence, and `count` fills the gap of that
  name, so the number that chooses is the number shown. The categories are no keys of the
  module. `plural_category` is written into
  the module at build time from Babel's CLDR rules, for whole counts, and equals
  `babel.plural.to_python` for every locale Babel ships; no server needs Babel at runtime.
  The Python module writes `count` as plain digits, because the grouping and the digit shapes
  of `Intl.NumberFormat` need the CLDR data of the language at run time, so a count of 1000
  or more reads differently there than on the page where the language groups digits. Babel's
  CLDR release and the browser's differ for some smaller languages, so a family is checked
  against Babel's categories; where the page's `Intl.PluralRules` gives such a language a
  category the family lacks, the sentence falls to `other`.
- LANG-12 (retired). LANG-26; the proposals held by review hold the rest.
- LANG-13 (retired). LANG-27; the proposals held by review hold the rest.
- LANG-14: A shipped unit has one catalog per language, read by both sides. The generator emits
  one TypeScript module per language, whose key type comes from the source module, and a
  Python module where the server sends tokens, serves a script-less page (LANG-17) or a
  Python test reads texts. It also writes a loader, `index.ts`, beside the language modules:
  `languages`, `Language`, `sourceLanguage` and `loadWords(language)`, which imports the
  language's module on demand, so the list of languages always equals the catalog files. The
  app reads `<html lang>` and calls the loader once, when it starts. Server tokens are typed
  against the module's key type, so that every token the server can send is a key. Rejected:
  a second catalog for the server, which doubles the source of truth and the freshness check;
  one module holding every language, which ships every language to every person.

webauth's host contract holds "A person's language" and "The page shell" for the next four retired IDs.

- LANG-15 (retired). webauth's LANGUAGE-13 to LANGUAGE-17.
- LANG-16 (retired). webauth's LANGUAGE-01 to LANGUAGE-13 and LANGUAGE-23.
- LANG-17 (retired). webauth's SHELL-02, SHELL-03, SHELL-05, SHELL-10, SHELL-15 and SHELL-18.
- LANG-18 (retired). webauth's LANGUAGE-21 to LANGUAGE-26.

- LANG-19: The kit ships its components' words per language as the generator's modules and
  loader. The app loads them with `loadKitWords` for the page's language, as it loads its own,
  and passes them to every kit component; a component reads no language itself. The app passes
  its generated `Language`, never a literal or a cast, so
  the app's type check fails when it offers a language the kit lacks.
- LANG-20 (retired).
- LANG-21: German is the source language (LANG-6). Wherever this document says "the German
  catalog" or "the source", an app with a ruled deviation reads its own source catalog.
- LANG-22: A catalog entry is gettext's standard shape, keyed in `msgctxt`. The source
  language's file holds each key with its text in `msgid` and an empty `msgstr`. A
  translation's file holds the same `msgctxt`, the source text it was translated from as
  `msgid`, and the translation in `msgstr`. Every catalog, the source's included, carries a
  `Language` header equal to its file stem, which is the BCP 47 tag (`pt-BR`), not the POSIX
  form (`pt_BR`) that gettext tools write; the check fails on a catalog without it. A plural category the source lacks takes the
  source's `other` text as its `msgid`. Freshness is a comparison by key, never Babel's
  catalog update, which matches entries by text across keys and drops categories the source
  lacks. The check fails when a translation's key set differs from the source's (LANG-11),
  when an entry is empty (a `msgstr` of whitespace only is empty) or fuzzy, or when a translation's `msgid` differs from the source's
  current text for its key. The generator's sync (`design-catalogs --sync`) brings a translation in
  line by key: it adds missing keys with the source text as `msgid` and an empty `msgstr`, sets
  a changed `msgid` to the source's text, keeps the old `msgstr` and marks it fuzzy, removes
  keys the source dropped, and gives a plural family exactly the categories of its language.
  It keeps the header, the order of the entries and the comments and flags of the entries it keeps,
  writes nothing for a catalog that already follows its source (Using the generator names what
  Babel's writer normalises in one it rewrites), and writes catalogs only: the modules follow from
  `design-catalogs` once the translations are written, so a change goes in the order sync,
  translate, generate, check. Fuzzy means "stale,
  to be re-translated", not "awaits a human" (LANG-6). The agent that changes a source text
  runs the sync, writes the translations and clears the marks in the same change; nothing
  needs a network, key or provider, and the committed catalog is the build's input. The
  remaining risk: clearing a mark without translating defeats the check, which is an aid for
  cooperative agents.
- LANG-23: Catalogs live at `frontend/src/lib/catalogs/<tag>.po` and
  generated modules beside the code that imports them, in the unit's directory, unless the
  unit's declaration, which the generator and quality's rule read, names other paths. The
  declaration is the optional table `[tool.design-catalogs]` in the `pyproject.toml` of the
  unit's directory (see Using the generator). A file in the module directory that no catalog
  produces is a stray, which `--check` fails; a dotfile (`.gitkeep`) is no stray.
- LANG-24 (retired).
- LANG-25: A sentence with a part the page sets apart (emphasis, code, a link) stays one
  text and marks that part as `{#name}…{/name}`, the markup placeholder of Unicode
  MessageFormat 2, only the open and close pair. The name is a plain identifier the app
  chooses (`strong`, `code`, `terms`); the page alone decides the element, its attributes and
  any link target, and the text never carries them. A marked part holds literal text and gaps,
  is not empty and holds no other marked part. A translation keeps the source's markers, each
  name as often as the source, and may move them and the gaps anywhere in its sentence; every
  entry of a plural family carries the same markers. In the TypeScript module a text with
  markers returns a list of parts, each a string or `{ marker, text }` with its gaps filled,
  which the page renders as text, never as HTML; a Svelte page renders them with the kit's
  `Marked` component. In the Python module `text()` returns the
  sentence without its markers, as MessageFormat 2 formats markup to a string by default. A
  page without script reads no marked text while the Python module returns sentences without
  their markers; parts in the Python module wait for such a page. Markup the page derives from
  data, such as a highlighted search match, is no catalog text. Rejected: XML-like tags
  (`<b>…</b>`, `<0>…</0>`), which make `<` syntax in every text; HTML in the text, which needs
  a sanitiser and `{@html}`; a gap whose value is a rendered element, which cannot mark words
  that are themselves translated; a sentence split around its marked part (LANG-9).

  ```po
  msgctxt "retention.archiveConfirm"
  msgid "Archive {#strong}{count} takes{/strong} and delete {#strong}{deleted}{/strong}. {#help}Learn more{/help}"
  ```

  A Svelte page renders the parts with the kit's `Marked` component, one snippet per marker
  name. It renders the list in place with no element and no white space of its own; a
  missing snippet, a snippet written in place for a name the sentence lacks and a snippet
  that takes the text as a string are type errors, which holds only while the parts keep
  their literal marker names (a list whose marker is typed `string` accepts a record of any
  keys, so a missing snippet fails at render time). It does what this each block does, with
  text interpolation only, but writes it on one line so that it adds no white space:

  ```svelte
  <script lang="ts">
    import { words } from "./de";

    const parts = words["retention.archiveConfirm"]({ count: 3, deleted: "2" });
  </script>

  <p>
    {#each parts as part}
      {#if typeof part === "string"}
        {part}
      {:else if part.marker === "help"}
        <a href="/help">{part.text}</a>
      {:else}
        <strong>{part.text}</strong>
      {/if}
    {/each}
  </p>
  ```
- LANG-26: The Python module's `message` and `message_of` give the token as `{"key": key, "values": values}`, `count` a number and every other gap a string, and refuse a marked key or misfitting values; the loader's `Message` type accepts exactly that JSON.
- LANG-27: `message_text` and `messageText` word a token as a given language's words do; for a lost key the first raises `KeyError`, the second gives `undefined`; for a newly marked key the first drops its markers, the second gives `undefined`.
- LANG-26 and LANG-27 hold for a module whose declaration sets `messages = true`.
- LANG-28: Where a unit's declaration sets `templates = true`, the generator writes `templates.ts` beside the loader: every language's catalog texts by key, markers removed, the table the Python module holds as `WORDS`; only tests import it.

### Proposed: rules held by review

These are proposals no machine checks; review holds them.

- An app's default language is the source language unless the app states another. The
  languages an app offers are its catalog files, nothing else.
- Content never follows the interface language: lyrics, slides, chat messages and names.
  Where an app needs content's own language (for example to mark a span with `lang`), the
  content carries a tag of its own. An agent's reply follows the message that caused it
  (LANG-5); where no message did, such as a click, the app passes the person's interface
  language to the agent. That is no language rule inside the agent's prompt.
- The server sends tokens (a catalog key and named values) and data, never a sentence for a
  person. A response may carry a sentence for agents beside the token; the page never shows it.
- The token has one shape in every app: a field `message` holding `key` and `values`, beside the
  field that carries the sentence for agents where the response has one. The shape holds where a
  response carries a text for the person; a domain token that the page maps to its own key (a
  refusal's reason, a game's ending) is data and needs no `message` field.
- A response with several texts for the person carries one token per text, each in
  `<field>_message` (`key` and `values`) beside the unchanged sentence for agents in `<field>`,
  such as `error_message` beside `error`; `message` stays the form for a single text. Rejected: a
  token nested inside each agent field, which changes the shape agents already read, and a list of
  tokens, where the page could no longer tell which text is which. Tool descriptions for agents
  and log lines are not interface text.
- A text that is stored, such as a failure message in a database, stores its token and data,
  never the sentence; the page renders it in the reader's language.
- The rule for new text: no new literal sentence in markup, no sentence from the server.
  Literal strings in script (toasts, confirm dialogs) are bound by it too, but no machine
  catches them; the scheduled audit finds them.

## Ruled rules held by review

This section holds contract rules: the fleet standard for languages.

No app stores a person's language or offers its own language switch; the person changes it
at the identity provider's account.

The German version of a legal text binds. Each further language gets a reading version that
says so. The approach is checked legally once before the first reading version ships. The
reading versions are translated by a model like every other text (LANG-6), with no human
review as a condition.

An agent answers and speaks in the language the person wrote or asked in. No app fixes a
language for its agents.

Behaviour tests run in one language and find elements by catalog key. A further language
costs a static catalog check and one render pass per surface.

What is used as is: Babel reads the `.po` files and gives the CLDR plural
categories per language; the browser's `Intl` formats numbers, dates, lists and plurals.
What is built: one thin generator (several languages, typed named gaps, plural families, a
TypeScript and a Python module, `--check`) and webauth's small resolver (LANG-16). The
generator ships in design's Python wheel, used at build time only, with Babel as its
dependency. The check rule that requires it lives in quality. Libraries weighed and rejected:

- Paraglide JS: no gettext `.po`, so it fails LANG-1; Python reads its messages only as raw
  JSON.
- Lingui: reads `.po` and emits typed modules, but puts ICU syntax into `msgstr`, which
  Python cannot format without a C++ binding, and adds a runtime and macro dependency to
  every app.
- inlang's CLI: no stale check; its machine translation needs a provider key.

Also rejected: a copy per app, where the copies drift; the resolver in design's wheel, which
adds a runtime edge to every app server and a webauth-to-design direction, while every app
server already depends on webauth.

The generator with its catalog checks ships from design; the language resolver lives in
webauth; the markup scan and the rule that requires the checks live in quality.

## Tests and checks

One question governs this section: what does a further language add that a test must see?

- **Behaviour tests run in the source language.** A behaviour test never finds an element by
  a literal; the expected text comes from the generated module of the source language, by
  key. No app parses a catalog in a test, and the render pass below is the one test helper design
  ships; every other stays excluded.
- **One owner per check.** The generator's `--check` holds all catalog validity and runs in
  the app's own lint and in CI:
  - the key set equals the source's, except that a plural family holds exactly the categories
    of its own language and the same gaps in every entry but the count (LANG-11);
  - no entry is empty or fuzzy, and every catalog's `Language` header equals its file stem
    (LANG-22);
  - each translation's `msgid` equals the source's text for its key (LANG-22);
  - each value's named gaps equal the source's, and no key is missing (LANG-10);
  - each value's markers are well formed and unnested and equal the source's, each name as
    often (LANG-25);
  - the generated modules and the loader are current.

  The type check holds the rest of the key contract: server tokens are typed against the
  module's key type (LANG-14), and the kit ships every language the app offers, by the app's call of
  `loadKitWords` with its generated `Language` (LANG-19).
- **quality's rule** (a) requires the `--check` in the app's CI and the render pass below, and
  (b) owns the scan for literal text in markup, in a text or in a human-readable attribute
  (presentator's `scripts/check_catalog_purity.py` is the reference), with a baseline that
  only shrinks.
- **The render pass.** An automated test of the app that runs in CI on every change, per
  further language, at the mobile and the desktop width (390×844 and 1280×800, which the
  helper exports; an app may add more). quality requires its presence. design ships it as the
  one test helper: `assertRenderPass` of `overnightworks-design/testing` and `assert_render_pass`
  of `design.testing` run one script over a Playwright `Page` or `Frame` (the sync API in
  Python; the async one is not supported until an app asks for it). The app first awaits its
  own ready sign, the check awaits `document.fonts.ready` and reads the page once, and one
  error lists every finding with its place: the tag, id and classes, and the attribute's name
  for an attribute. It finds:
  - a catalog key, the kit's and the app's own, as a whole token in text, in `aria-label`,
    `title`, `placeholder` or `alt`, or in the `value` of a submit, button or reset input; a
    key followed by a sentence period is a finding, a key inside a longer token is not;
  - an `<html lang>` that is missing or differs from the language;
  - an element whose scroll width exceeds its client width, unless it scrolls by design:
    scroll regions, ellipsis text on a clipping box, elements no wider than 1 px and regions that clip their own
    overflow (`overflow-x: hidden` or `clip`) with no word cut at their edge skip by themselves,
    and the app names the other regions that may overflow, in two options. `allowOverflow`
    (`allow_overflow`) names boxes: each matched element, as drawn (rotation included), with
    everything inside it, may reach past every element around it, and no element around it is
    reported for it, while the box and each element inside it are measured against their own
    width like any other, so a word wider than its holder is still a finding; rotation alone is
    none, and the mixed measurement of a rotated box that clips is a named gap. A box's own
    decoration (a pseudo-element) reaching past it is a finding on the box.
    `allowOverflowWithContent` (`allow_overflow_with_content`) names regions excused whole: no
    element inside is measured, which a box with such decoration needs. An element in both is
    excused whole, an entry that matches nothing does nothing, and a bare string for either is
    a usage error. An element's overflow is named once, on the innermost overflowing element;
    a parent that overflows for its own reason, measured without its excused elements, is
    still reported, also beside an excused box with a finding of its own; a
    descendant that clips or scrolls its own overflow (`overflow-x` hidden, clip,
    auto or scroll) is judged by itself, and what lies below it never counts against a region
    around it, while its own box still does; an ellipsis on a box that does not clip is no
    exemption, because it draws none; the
    rows and row groups of a table with collapsed borders are measured against the table's border box, because Firefox sizes them
    half a border narrower than their content, while cells and every other element keep their
    own client width; and a document whose scroll width exceeds its client width;
  - `[object Object]` or a function's source in text, as `String(fn)` prints it: a `function`
    source, named or not, `async` or a generator, whose parameter list is followed by `{`; a
    `class` source with its `{`; an arrow whose parameters are in parentheses or whose body is
    a block. Prose such as "Settings => Profile" or "the function (see below)" is no finding,
    and neither is an arrow of one bare parameter with an expression body (`e => e + 1`,
    `async a=>a`), which prose writes the same way, nor a method shorthand (`m(a){return a}`, a getter, `async m(){}`); prose with a word in parentheses before an arrow, such as
    "Pick (one) => then continue", is a finding, the price of reporting every parenthesised arrow;
  - a text left in another language: a visible text, a sentence (LANG-29), or one of the five
    attributes above, that equals after trimming and folding white space a text of another language's words, unless a
    text of the page's own language's words equals it. A word's texts are its catalog texts
    without their markers: the one text of a plain entry and every sentence of a plural family.
    A `{count}` gap matches only a written number (digits, with `.`, `,` and white space
    between them), every other gap any text, and `{{` and `}}` read as single braces. A page
    text without a letter is skipped, and which catalog texts are compared is LANG-33. The
    finding reads `text of "<language>" (<keys>): <place>`, for an attribute
    `text of "<language>" (<keys>) in <attribute>: <place>`. `<keys>` are the keys of that
    language's words whose text the page's text equals, the kit's and the app's, each once, in
    the order of the tables, the kit's first, joined by `, `; a plural family counts by its one
    key. The page's text itself is not printed, since a gap can hold what a person typed and the
    message ends in CI logs. Both
    wrappers hand the script the kit's own table whole (`templates` of the package,
    `design.words.WORDS` of the wheel) and, in `words`, the app's own generated table (its
    `templates`, its `WORDS`), whole and apart; the script joins them per language, and
    words of a language the kit's table lacks are a usage error, and the wheel's wrapper raises a
    `TypeError` naming `words`, with the language and key of a wrong entry, for anything but a
    mapping of languages to mappings of keys to a string or a mapping of plural categories to
    strings (`None` and an empty mapping mean no words of the app; a TypeScript caller has the
    type for this). The app names the regions that
    hold user content (`userContent`, `user_content`), whose text is not compared, as it names
    the regions that may overflow. Named gaps: English inside a longer text is not found;
    visually hidden text (an `sr-only` span) inside a sentence has a box and joins it; a
    leftover of a text LANG-33 leaves out, such as `{name}s`, is not found; a sentence that
    holds a custom element or a `selectedcontent` is not found, since neither is among the
    phrasing element names (LANG-29); a sentence broken by a `<br>` with no white space beside
    it is not found, since nothing is joined in its place (LANG-30); nothing stops an app's
    production code importing its `templates.ts`; and the list of findings has no cap.

  Elements without a box and elements with `visibility: hidden` are skipped, except the
  selected option of a visible select, which is its label; attributes are read on visible
  elements only; a descendant with its own `lang` is still searched. An
  optional root selector limits the check to one region, whose own `lang` must equal the
  language; a selector that matches no element or several, or one element that is itself hidden (`display: none` or `visibility: hidden`), is a
  usage error, and the page-wide scroll finding stays page-wide. A selector the browser cannot
  parse, in this option, `allowOverflow`, `allowOverflowWithContent` or `userContent`, is a
  usage error too, whether or not an element would be tested against it; it names the option,
  by its TypeScript name in both wrappers, and the selector. Every new kind of finding is a
  breaking release of the kit.
  A delegated agent drives the surfaces once when a language is added.
- **Tested once, outside the app:** the resolver (LANG-16), the generator and the freshness
  check. An app tests only that it calls the resolver and writes `<html lang>`.
- **Not tested per language:** flows, permissions, state, and the output of `Intl`.
  The wording of a translation is corrected later as an ordinary change (LANG-6).

### What the render pass compares

Decided by the head.

- LANG-29: A sentence holder is the smallest element with two or more non-blank visible text
  nodes, no one child holding all of them, and only phrasing content by element name inside
  it (the insides of `svg` and `math` aside).
- LANG-30: A sentence is its holder's visible text nodes joined in document order with nothing
  between them, comments ignored. Only the language comparison reads it, under the same gap
  and own-language rules.
- LANG-31: A sentence finding names the holder, and an element's identical line prints once. A holder
  inside a user-content region is skipped; one that contains such a region is compared with
  its text joined in.
- LANG-32: An `svg` or `math` element, and any element inside one, is no sentence holder, so
  a drawing's labels are never joined into a sentence of their own.
- LANG-33: A catalog text with a gap other than `{count}` is compared, as another language's
  or the page's own, only if two letters stand next to each other outside its gaps. Any other
  text needs one letter there.

## Using the generator

For the engineer of an app who takes `design-catalogs`. The rules are above; this section
is how the command, the loader and the kit's words are used.

### Taking it

`design-catalogs` is in the wheel only, and it needs Babel, which only the extras install:
`catalogs` is the one an app that runs the generator takes, and it requires `po`, the
extra that carries the Babel bound. An app that takes the wheel for `design.css` gets no
Babel. An app pins design by the release's git tag in an inline table under
`[tool.uv.sources]` and names it bare, with the extra `catalogs` in its dev group:

```toml
[dependency-groups]
dev = ["overnightworks-design[catalogs]"]

[tool.uv.sources]
overnightworks-design = { git = "https://github.com/overnightworks/design", tag = "v<version>" }
```

`uv lock` records the commit of the tag. An app that also imports `design` at runtime names
`overnightworks-design` in `[project].dependencies` too, under the same source. Never pin
the wheel's address: Dependabot cannot read it in a `uv.lock`, and its whole uv job then
fails.

### The commands

- `design-catalogs` reads one `<tag>.po` per language and writes one TypeScript module per
  language, the loader `index.ts` beside them and, where the app declares one, a Python
  module. A text marks a part the page sets apart as `{#name}…{/name}` (LANG-25), and the
  module returns the sentence as a list of parts that the kit's `Marked` renders.
- `design-catalogs --check` writes nothing and fails on a broken catalog, a missing, empty,
  fuzzy or outdated translation, a module or loader that is missing or differs from its
  catalogs, and a file in the module directory that no catalog produces.
- `design-catalogs --sync` brings every translation catalog in line with the source by key
  (LANG-22) and writes catalogs only. A catalog the sync has to change keeps its header and
  the order of its entries and is rewritten through Babel's writer: its lines are wrapped
  at the fixed width, line endings become LF, a `#|` previous-msgid comment turns into a
  translator comment (`# | msgid "..."`), obsolete (`#~`) entries lose their flags and
  extracted comments, and the file ends in a blank line. A catalog already in line with its
  source is not touched, and a second run changes no byte. It needs no network.

A change to the source texts goes in this order: sync, translate, generate, check. Change
the source catalog, run `design-catalogs --sync`, write the translations and clear the
fuzzy marks, run `design-catalogs` for the modules, and `design-catalogs --check` in the
app's lint and CI. `--sync` leaves empty and fuzzy entries behind, so `--check` fails until
the translations are written.

A text that is deliberately the same in every language (the kit's `aiMark.label`) is a plain
entry repeated in every catalog: the source's `msgid` and each translation's `msgstr` hold it.

Each run is in the directory that holds its declaration: the repository's root for an app
of one unit. A separately shipped unit in the same repository has its own declaration, its
own run and its own `--check`; its words never enter another unit's catalog. The optional
table `[tool.design-catalogs]` in that directory's `pyproject.toml` overrides the
defaults; paths are relative to that directory and stay inside it, the TypeScript
directory is not the catalogs directory, the Python module lies outside both, and an
unknown key or a wrong type fails:

```toml
[tool.design-catalogs]
source = "de"                           # the source language
catalogs = "frontend/src/lib/catalogs"  # <tag>.po per language
typescript = "frontend/src/lib/words"   # <tag>.ts per language
python = "src/app/words.py"             # no default: without it, no Python module
messages = true                         # default false: the message section of both modules (LANG-26, LANG-27)
templates = true                        # default false: the templates module beside the loader (LANG-28)
```

### The generated modules

The loader names the languages, which always equal the catalog files, and loads the words
of one language as its own chunk through dynamic imports. Every specifier between the
generated modules ends in `.js`, as standard ESM needs, so their compiled JavaScript loads
under plain Node without a rewrite; a bundler, Vitest, Playwright and TypeScript with
`moduleResolution: bundler` map the ending to the `.ts` file. `loadWords` is called only
with a member of `languages`: an unknown language is a type error, and at run time the
promise rejects. The page reads `<html lang>` once, when it starts:

```ts
import { languages, loadWords, sourceLanguage } from "./words";
const tag = document.documentElement.lang;
const language = languages.find((candidate) => candidate === tag) ?? sourceLanguage;
const words = await loadWords(language);
```

That snippet's module is the page's one entry module, which no second chunk imports at the
same time, so it may await at its top level. A module that two chunks import never awaits
at its top level: some Safari versions reject it.

The Python module holds `Key` and `Language`, `SOURCE_LANGUAGE`, `LANGUAGES`, `WORDS`,
`plural_category(language, count)` and `text`, for the app's Python tests and server; the
unknown-language error of `text` names the languages from `LANGUAGES`. It
needs no Babel at run time. A text names its gaps as `{name}`; a plural family is one key
whose entries are the CLDR categories of each language. `text("de", "chat.greeting",
name="Eva")` fills the gaps and raises on a missing or an unknown one, and on an unknown
language or key; `text("de", "table.seats", count=3, name="Eva")` names a family by its
key, chooses the sentence by the count and fills `count` as plain digits. The page gets
the same from the TypeScript module, a family as `words["table.seats"](3, { name })`.

A message is the server's token for a text a person reads: `{"key": key, "values": values}`.
The modules of an app whose server sends messages carry the message section: the app says so
with `messages = true` in its declaration, and without that key neither module has it. With
it, the Python module's `message` holds one constructor per unmarked key, called as
`message["chat.greeting"](name="Eva")`, or `message["app.name"]()` for a key without gaps. A
type checker holds a literal key to the unmarked keys and the call to the key's gaps. A key
known only at run time goes to `message_of(key, values)`: mypy refuses a key of type `str` in
`message[key]`, and pyright does not report it. An unknown or marked key raises `KeyError` on
the subscript `message[key]`; `message_of` raises a `KeyError` for an unknown key and a
`TypeError` for a marked one. Both constructors raise on a missing or unknown gap, a gap that
is no string and a `count` that is no integer. A stored count must be a JSON integer: `3.0` is
refused, as the page writes `3`. `message_text("de", message)` words a token on the server:
it gives the sentence `text` gives and takes a `Message` as it is. A token read back from
storage is checked the same way, raising a `KeyError` for a key the catalog lacks or an
unknown language and a `TypeError` for misfitting values; a key that has gained a marker
since gives its sentence without the markers. A catalog without an unmarked key, empty or
with every key marked, gets no message members in the Python module. With `messages = true`,
the loader gives the page the `Message` type, derived from `Words`, and
`messageText(words, message)`, which fills the key's entry, a family by its `count`, and
gives `undefined` for a key the words lack or one marked since the token was stored:

```ts
import { loadWords, messageText } from "./words";
const sentence = messageText(await loadWords(language), { key: "chat.greeting", values: { name: "Eva" } });
```

An app whose render pass runs through npm sets `templates = true`, regenerates and passes its
`templates` export as the render pass's `words`; with the wheel, it passes its generated `WORDS`.
The module is a test input: it holds every text of every language, so a page that imports it ships them all.

What the generated files mean for an app's tooling:

- The Python module is `# fmt: off`, with single-quoted texts and lines longer than the
  line length. An app whose ruff selects the line length (`E501`) or the quote rules (`Q`)
  ignores them for that file:

  ```toml
  [tool.ruff.lint.per-file-ignores]
  "src/app/words.py" = ["E501", "Q"]
  ```

- The module keeps one literal per key, so a text several keys share repeats, as the
  standard wants a key per place. An app that SonarCloud analyses excludes the module in
  `sonar-project.properties`, as the repeated literals trip `python:S1192`:

  ```properties
  # generated by design-catalogs, gated by design-catalogs --check
  sonar.exclusions=src/app/words.py
  ```

- An app with 100 % coverage thresholds omits the generated Python module from its
  measured set, because the module carries the paths for gaps and plural families whether
  or not the app's catalog uses them. It also excludes the loader `index.ts` from frontend
  coverage until a second language calls it, and while the app renders no message: the loader's
  renderer carries branches that only a message reaches. An app whose dead-code check runs
  at vulture's default confidence lists the module's members its code leaves unused in its
  allowlist or excludes the module.
- The TypeScript modules use four spaces and double quotes; an app whose prettier settings
  differ adds the words directory (`frontend/src/lib/words/`) to `.prettierignore`.

### Reading catalogs from Python

`design.catalogs` has two pure functions beside the command, for a tool that reads
catalogs exactly as `design-catalogs` does. They take text and bytes and touch no file:
the caller reads the files. `parse_catalog` needs Babel, the extra `po`, which a tool that
only reads PO files takes without adopting the generator; `catalog_directory` does not.

- `catalog_directory(pyproject_text: str | None) -> PurePosixPath` takes the text of a
  `pyproject.toml`, or `None` where there is none, and returns the catalogs directory it
  declares, relative to that file's directory. Without the table, or without a file, it
  returns the default directory. Text that is not TOML, or a table the command refuses,
  raises `DeclarationError`.
- `parse_catalog(content: bytes, name: str) -> ParsedCatalog` applies the command's strict
  parse to the bytes of one `.po` file: strict UTF-8, closed strings and Babel's
  invalid-file errors. `ParsedCatalog.language` is the header's `Language`, or `None`, and
  `ParsedCatalog.entries` holds every entry in file order as a `CatalogEntry`: `msgctxt`,
  `msgid`, `msgstr` (one string per form, empty ones included) and `fuzzy`. The header and
  obsolete (`#~`) entries are not entries. A malformed file raises `CatalogFileError`, whose
  message names `name` and, where known, the line.

### The kit's words in an app

The components that take `words` are listed in the README. Each takes them as the required
prop `words: KitWords`, holds no default and reads no language itself, so a page cannot
show one language on another's page. To override one word, pass a spread typed as
`KitWords`: `words={{ ...kitWords, "account.logOut": "Exit" }}`. The tarball ships the
words per language, each as its own chunk, and the package root and the export
`overnightworks-design/words` offer:

- `loadKitWords(language)`: the words of one language, as a promise. The caller passes the
  language.
- `KitLanguage`: the languages the kit ships.
- `KitWords`: the shape of one language's words.

The export `overnightworks-design/words` holds these three and nothing else, no component,
so a plain Node process can import it, which the package root cannot: the root re-exports
`.svelte` files, which Node does not load. A Playwright spec names the kit's texts from it:

```ts
// tests/sign-in.spec.ts
import { expect, test } from "@playwright/test";
import { loadKitWords } from "overnightworks-design/words";

test("the sign-in page offers the kit's log-in text", async ({ page }) => {
  const words = await loadKitWords("en");
  await page.goto("/en/");
  await expect(page.getByText(words["signIn.logIn"])).toBeVisible();
});
```

The wheel's `design.words` is the same words in Python, for an app's tests and not for its
server; it needs no Babel and no extra. It is a test kit in quality's sense: other
repositories' tests are its accepted users, only `design.testing` imports it, and the kit
does not turn `messages` on, so it has no message section.

An app loads the kit's words for the page's language as it loads its own (LANG-19). A
prerendering `load` serves each language once. The type of the `loadKitWords` call checks that
the kit ships every language the app offers: it takes a `KitLanguage`, so the app's generated
`Language` fails the type check when the app offers a language the kit lacks:

```ts
// src/routes/[language]/+page.ts
import { languages } from "$lib/words";

export const entries = () => languages.map((language) => ({ language }));
```

```ts
// src/routes/[language]/+layout.ts
import { loadKitWords } from "overnightworks-design";
import { languages, loadWords } from "$lib/words";

export const prerender = true;

export const load = async ({ params }) => {
  const language = languages.find((candidate) => candidate === params.language) ?? languages[0];
  return { words: await loadWords(language), kitWords: await loadKitWords(language) };
};
```

The root layout awaits both loaders in its `load`, as the example does, and never at the
top level of a module.

Two kit words state why a host refuses a person a seat where an agent sits, under the key family
`seatRefusal`, so every app with places shows one wording. `seatRefusal.agentsUnavailable` is a
plain sentence for a seat under no valid list. `seatRefusal.notKnownYes` is the kit's first
marked word: its part `switch` is the link to the person's sharing switch, and the host
supplies the target and renders the parts with `Marked`. The Python `message` and `message_of` of an app
that turns on `messages` refuse the marked key (LANG-26), so a Python host sends its own reason code and
the page picks the word.

## Deviations

A deviation is asked for at design, as marketplace's `docs/standards.md` ("How a standard
works") requires. The request names enduring harm: a lost capability, recurring upkeep, an
unmet operational constraint or a credible risk, with its uncertainty stated. design's head
reviews it. Only the operator rules it, and the ruling is recorded here.

An app whose texts are English today converts to a German source or asks for a deviation.

Ruled today: songmaker keeps English as its source
catalog, and German is generated from it as its first added language. Its keys are neutral
identifiers (LANG-9), so the source can change later without a code change.
