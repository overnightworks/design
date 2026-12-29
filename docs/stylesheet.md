# design stylesheet reference

Reference of `design.css` and the components' words, for an engineer writing
markup against the kit.

## What `design.css` owns

The wheel's `design.css` owns the family tokens and the
`@font-face` rules for Oswald and Open Sans. The token names are the release's
`design-<version>-tokens.txt`, which `scripts/list_tokens` prints for any stylesheet.
Light is under `:root` and `[data-theme='light']`; dark sits under the device media
query guarded by `:root:not([data-theme='light'])` and under `[data-theme='dark']`,
so with no choice the page follows the device and either attribute on the root
forces its theme. Each theme sets `color-scheme`, so an app sets none. Everything
domain-specific stays with the app.

The stage and glass tokens are the exception to the themes: `--stage`,
`--on-stage`, `--on-stage-soft`, `--glass` and `--glass-dark` are the same in
both, because a video stage is dark in either. `HearingSwitch` and `EarMark`
read them.

The same attribute on any other element marks a surface that is dark (or light) in
either device mode, such as a game table or video stage. The nearest marked
ancestor wins at any depth, under either device mode. The limits:

- The region resolves the design tokens and `color-scheme`, but it paints nothing
  itself. The app sets `color: var(--text)` and `background: var(--bg)` on the
  region, because the page's computed values do not recompute inside it.
- The app's own tokens (`--primary`, `--accent`, `--on-accent`) and any token the
  app derives at `:root` from design tokens stay root-only. Inside a region they
  keep their root values, so the kit's parts show the root's accent unless the app
  writes its own values under the region's `[data-theme]`.
- A rule keyed to the root's attribute or to the device media query follows the
  root or the device, not the nearest region. `:root[data-theme='dark'] x` matches
  only when the root carries the attribute, so it also styles an `x` inside a
  light region of that root and never one inside a dark region of a light or
  unmarked root. A `@media (prefers-color-scheme: dark)` rule matches by the device
  alone, so on a dark device it styles content in every region, light or dark,
  whatever the root, and on a light device it styles none.

The kit promises its palette at WCAG 2.2 AA in both themes, and the consumers' axe
gate judges it on a page of one sample per pair:

- Every neutral surface (`--bg`, `--bg-deep`, `--surface`, `--surface-hover`,
  `--header-bg`, and `--card-bg` over `--bg`) carries `--text`, `--text-muted`,
  `--ok`, `--busy` and `--fail`.
- Each soft surface (`--ok-soft`, `--busy-soft`, `--fail-soft`) carries its own
  state colour and `--text`; `--text-muted` on a soft surface is not promised.
- `--on-stage` and `--on-stage-soft` sit on `--stage` and on `--glass` and
  `--glass-dark` over it.
- `--on-accent` sits on the consumers' own test accent only; an app's accent is
  the app's to check.

It also owns a heading rule and four classes. The rule sets `h1` and `h2` in the
family display font (`--font-display`), spaced and uppercase, so text the app
writes keeps the family's uppercase without a rule of its own. The first class,
`as-typed`, turns the case transform and the letter-spacing off. Text a person
typed (a name, slug or address) keeps its case, also in `h1`, `h2` and the page
head's `h3`. An app marks such text with `as-typed` on the element that holds
only the typed text: a `span` inside the heading, because a heading's own
selector may outrank a single class on the heading itself. The second, `legal`, is the look of the legal row, described under [Writing the legal row by hand](#writing-the-legal-row-by-hand). The third and fourth, `sign-in-card` and `sign-in-action` (with `primary` or `secondary`), are the look of the sign-in card and of its buttons, described under [Drawing the sign-in card by hand](#drawing-the-sign-in-card-by-hand).

```html
<h3>Source <span class="as-typed">talks</span></h3>
```

## What the fail colour marks

The sentences in this section are ruled.

The fail colour (`--fail` and `--fail-soft`) marks only two things: that something failed, and a control that deletes something for good. Such a control is the Delete in a menu or a toolbar and the button that confirms a deletion. A delete icon beside each row stays neutral, so the signal does not wear out.

## Sign-in wording

The sentences in this section are ruled.

Sign-in wording is identical in every app. The kit's catalogs carry these strings verbatim; no button names Keycloak:

- en: "Log in", "Log out", "You are logged out.", "No access", "Login failed", "Try again", "Legal"
- de: "Anmelden", "Abmelden", "Du bist abgemeldet.", "Kein Zugang", "Anmeldung fehlgeschlagen", "Erneut versuchen", "Rechtliches"

## The components' words

The tarball's components that take `words` (the README lists them) take their words from the kit's catalogs: the app loads them with `loadKitWords` for the page's language and passes them as the required prop `words`, see [Languages](languages.md#the-kits-words-in-an-app), which requires that the kit ships its words per language.

`SignInPage` shows the strings above, the failure banner of a login that failed, the sentence of no access, which names the app, the sentence of a sign-in that did not finish, the words of the signing-in state and the words of the window-blocked state. The list above binds the sign-in words in the kit's catalogs; the de strings of the other words are not ruled.

`AccountMenu` shows the name of the theme row, its three choices and "Log out". The de strings of the theme rows are not ruled.

`LegalLinks` takes the words for the row's accessible name alone, "Legal" in en and "Rechtliches" in de; the labels and addresses of the links stay the app's.

`AgentControl` shows the three action words, the two accessible-name patterns (which include the agent's name), the empty sentence (an empty list shows `agent.placeFull` instead when the app sets `full`; with rows, `full` shows `agent.placeFull` once below them in the same style; while a refusal is set, with rows or without, only the refusal shows, so the sentence never stands twice), the two outcome words for a call that ended without an answer or while the agent is busy (two further outcomes, owner away and someone present having said no to agents, reuse the `owner-absent` and `not-everyone-agreed` refusal sentences), and the six refusal sentences, one for each of `not-allowed`, `owner-absent`, `place-full`, `agent-unavailable`, `try-again` and `not-everyone-agreed` (the last refuses only a call, never a send-away). The de words are ruled: "Rufen", "Wird gerufen…", "Keine Antwort", "Gerade beschäftigt", "Bitten zu gehen", "Mozart rufen", "Mozart bitten zu gehen", "Gerade ist kein Agent erreichbar." and the refusals "Das darfst du bei diesem Agenten nicht.", "Sein Besitzer ist nicht hier.", "Hier ist kein Platz für einen weiteren Agenten.", "Der Agent ist gerade nicht erreichbar.", "Das hat nicht geklappt. Versuch es noch einmal." and "Hier hat jemand Nein zu Agenten gesagt." A `here` row draws its ask-to-leave button only when the app passes `onSendAway`; without it the row shows the AI mark and the name. A `here` row with `turnState` also draws `TurnState` beside the name. A row's right side (the call or ask-to-leave button, the waiting text or the outcome) stays beside the name where one line holds both, as a row with a short name does; where it does not, the right side wraps onto a line of its own, right-aligned, closer to its own name than to the next row's name, and the name is cut, ending in an ellipsis, only when its own line cannot hold it. An ended row's outcome breaks into a second line where the row is too narrow for it; the waiting text does not. The full name stays in the button's accessible name. Any name wider than the whole row is cut with an ellipsis.

`HearingSwitch` takes the agent's name as the required `agent` and shows one label, "Agent may hear me" for `hear` and "I want to hear the agent" for `listen`. The `see` kind shows the short word "See". The chip's accessible name is words followed by the agent: `hear` and `listen` begin with the label they show, `see` with the full "Agent may see me", which contains the short word it shows. The names are "Agent may hear me: {agent}", "I want to hear the agent: {agent}" and "Agent may see me: {agent}", so a person who says the word they read reaches it; the compact chip takes the same name. The de words are ruled: "Agent darf mich hören", "Ich will den Agenten hören", and for `see` "Agent darf mich sehen" with the short "Sehen"; the named forms are „Agent darf mich hören: {agent}“, „Ich will den Agenten hören: {agent}“ and „Agent darf mich sehen: {agent}“. The en words are not ruled. With `compact` the chip is only its 26 px track, the icon on the knob and the label visually hidden but still the accessible name. Under a coarse pointer every chip, compact or not, takes a box of at least 44 x 44 px of layout, margin included, with the drawn chip centred in it, and that whole box is its hit area, so it overlaps no neighbour.

Only an on `hear` chip has a third state, not hearing, set by passing `notHearingReason`, a plain string already in the page's language that the kit shows as it is, markup included. The reason's presence decides, not its truthiness; the kit never invents one. The chip then has exactly three states: off; on and hearing; on and not hearing. A not hearing chip keeps its knob on and shows its ear struck through as the off chip does, shows the reason after the label in the full form and not in the compact one, and carries "Hört gerade nicht: {reason}" / "Not hearing right now: {reason}" as its accessible description and title; its name stays. It stays pressable, and a press turns it off. Where space runs out the reason ends in an ellipsis first, then the label; the name and the title are never cut. The chip announces no change; whether to is the app's call.

`EarMark` shows the agent's name in a pill. Its `kind` is `hear` by default, the ear alone, whose accessible name has two patterns, which the title repeats: "{agent} hört dich" on the person's own tile and "{agent} hört {name}" on another person's. The de words and the en words, "{agent} hears you" and "{agent} hears {name}", are ruled. With `compact` the mark is only its symbols, with no text, under the same role, name and title and in the same place. Passing `notHearingReason` draws the not hearing look: the disc loses its accent ring and shows the ear struck through, the pill shows the reason after the name, and the name and title read „{agent} hört dich gerade nicht: {reason}“ / „{agent} hört {name} gerade nicht: {reason}“, in en "{agent} isn't hearing you right now: {reason}" / "{agent} isn't hearing {name} right now: {reason}". Where the pill's one line runs out of room the reason moves to a second line of the same pill, under the name; the name stays whole on the first line and ends in an ellipsis only where it alone is wider than the pill, and the reason wraps over as many lines as it needs, never cut and with no ellipsis. A reason that fits on one line, the hearing look and the compact form do not change. The app keeps its reasons short, because the kit shows what it gets; the mark's name and title, which carry the whole reason, are never cut. The mark is never operable and announces no change. Two agents with the same name look alike.

`kind` `see` draws an eye, for an agent that may see the person and does not hear them, and `hearAndSee` draws both, for one that does both. One symbol stands in a round 30 px disc; two stand in one upright capsule, 30 px wide and 52 px high, ear above eye, with the pill centred on it where there is no reason. The names read „{agent} darf dich sehen“ / „{agent} darf {name} sehen“ and „{agent} hört dich und darf dich sehen“ / „{agent} hört {name} und darf {name} sehen“, in en "{agent} may see you" / "{agent} may see {name}" and "{agent} hears you and may see you" / "{agent} hears {name} and may see {name}". A `hearAndSee` mark that does not hear strikes and softens the ear alone, keeps eye and ring in the accent, sets the pill from the top as above and reads „{agent} darf dich sehen, hört dich aber gerade nicht: {reason}“ / „{agent} darf {name} sehen, hört {name} aber gerade nicht: {reason}“, in en "{agent} may see you but isn't hearing you right now: {reason}" / "{agent} may see {name} but isn't hearing {name} right now: {reason}". These words for seeing are design's choice, not ruled ones: "may see", because the permission stands and the agent takes single pictures. The mark's height is the larger of its symbols (30 px, or 52 px for both) and, with a reason, 4 px plus 22 px per line of the pill; its width does not change. `see` takes no reason, so an app keeps kind and reason in one record of type `EarMarkProps` and spreads it, or branches on hearing: a computed kind beside a separate reason does not compile.

The not hearing look uses no fail colour: "busy" is no failure, the themed `--fail` reads poorly on the video stage, and a mark that stays on many tiles would wear the signal out; it is told apart from hearing by shape.

`TurnState` shows one word for each stated turn outcome: `not_enabled` "Nicht freigeschaltet" / "Not enabled", `busy` "Gerade ausgelastet" / "At capacity right now", `budget_spent` "Budget aufgebraucht" / "Out of budget" and `unavailable` "Gerade gestört" / "Not working right now". The words are not ruled; `turnState.busy` is not the call outcome `agent.busy`. The word wraps under the mark when its line cannot hold both, stays on one line where it can, and wraps at its spaces, each line centred under the mark, when its own line cannot hold it. The mark is decorative and the part has no role or live region, because it states a standing condition.

`HelperChat` shows eight words: the send button's name "Senden" / "Send", the thinking line "{name} denkt nach…" / "{name} is thinking…", the tool-call row "Werkzeug benutzt: {tool}" / "ran tool: {tool}", the loading state "Chat wird geladen…" / "Loading chat…", the composer's accessible name "Nachricht an {name}" / "Message to {name}" and the message list's accessible name "Unterhaltung mit {name}" / "Conversation with {name}", the visually hidden speaker line that begins every message "{name}:" and the person's name in it "Du" / "You". `{name}` is the helper's name, which the app passes as `helperName`. The empty hint, the placeholder, the failure sentence and the messages are the app's.

## What the components do beyond their types

`src/lib/types.ts` documents each component's props and behaviour. These facts are not in it:

- `AgentControl` shows an `ended` row's outcome for four seconds, the same in every app, then draws the row as the call key when the row's `callsAgain` is true and does not draw it when it is false; an empty drawn list shows the same sentence as an empty list, and `full` is judged on the drawn rows. `callsAgain` is the agents service's fact (`control_row(offer, None)` lists the agent as available): an app passes it on and computes nothing of its own. The control remembers per page, in page memory and never in storage, which outcome of a row it has shown, and does not show it again, after a gap in the list, a remount or the same row passed anew, until it has drawn that row in another state (an app passes `inviting` while a call is under way) or the row carries a different outcome. An outcome that was showing when the control unmounts, as when a panel closes, counts as shown; one whose row left the list before it ran out shows for the full four seconds when the row returns. A change of only `callsAgain` redraws the row at once without the outcome. The memory grants nothing: a call key it draws is checked by the app's server when pressed, like any call. A reload forgets it, so an ended row the app still lists shows its outcome once more. An app keeps no bookkeeping of shown outcomes and needs no timer. The kit invents no reason: it shows the outcome the app passes. An `ended` row shows the outcome muted, with a small icon and no key, in place of the waiting text.
- `HearingSwitch` and `EarMark` always sit on a video, so the glass and the light ink are their own. The app decides when a tile is too narrow for the full `HearingSwitch`, where the chips stand and what a switch does; the app mounts `EarMark` from what that person allows the agent: their hearing switch on gives a kind that hears, hearing that fails adds the reason, hearing off with seeing allowed gives `see`, and neither gives no mark. It stacks the marks of several agents, each with its own state, compact marks aligned at 30 px width.
- `HelperChat` sets its messages in an `ol` with `role="list"` named by `helperChat.listLabel` and the helper's name, each message an `li` that begins with a visually hidden speaker line (`helperChat.speaker` with `helperChat.you` or the helper's name), also on a message without a bubble. The list has no live region, so the thinking line's `role="status"` is the only announcement of the conversation, and the scrolling element is a focusable `region` with the same name.
- `HelperChat` draws the app's pick list when the app passes `composerPick` (`HelperPick`): a `listbox` named by the app's `label` above the field in the composer's flow (it shrinks the conversation and covers none of it; a conversation scrolled to its end stays at its end while the list opens, resizes and closes), one `option` per key wrapping the app's content, the active one outlined in `--text`, and a `role="status"` line that holds the app's `empty` text only while the list is open with no candidates. While `composerPick` is present and the field is writable, the field carries `aria-autocomplete="list"`, `aria-haspopup="listbox"` and `aria-controls`, and `aria-activedescendant` only while the list is open with an active key; a hidden list stays in the document so these never change dynamically. The part scrolls the active option into view, keeps the focus in the field on a pointer press anywhere in the composer's box, and calls `onDismiss` on Escape (not cancelled, not during IME composition) and on the field's blur while the list is open. The app keeps the candidates, the open state, the active key and the keys that move and pick. A read-only field offers no list. What a real screen reader announces is not proven; the drives read Chromium's accessibility tree.
- `Marked` renders the parts that `design-catalogs` generates ([Languages](languages.md), LANG-25) and adds no element, white space, words or styles.

The tarball's `AiMark` component takes no props: it shows the kit's `aiMark.label`, the text "AI" in every language, so a caller passes nothing and an app's test finds the mark by that key (`loadKitWords` or `design.words.text`), never by the text. Its size is fixed, not relative to the place it stands in.

How many days a seated agent remembers is the kit's plural text `aiMark.keeps`, read as `words["aiMark.keeps"](days)` from `loadKitWords` or as `design.words.text(language, "aiMark.keeps", count=days)`. `AiMark` does not draw it: the app places it, also in the seat's spoken name if it wants it there, and shows no sentence for an accept without a keep period, since it invents none.

Each state has at most one way out: Signed out shows "Log in" and never redirects by itself; No access shows "Log out" (no "Back": the page is reached through the Keycloak redirect chain, so going back returns to Keycloak, which sends a live session straight back here), unless the app passes no log-out form, as inside a call's frame; Login failed shows "Try again"; Signing in shows only "Open in a tab", a link that opens the app in a tab of its own; Window blocked, shown when the browser blocked the sign-in window, shows only the same link.

Which refusal shows which page, and the redirect rule, are in webauth's [Signed out and refused](https://github.com/overnightworks/webauth/blob/main/docs/host-contract.md#signed-out-and-refused).

## Where the legal links stand

The sentences in this section are ruled.

The legal links stand in the same three places in every app, and no app writes its own legal-row markup:

- On every signed-in page, in the legal row of `AccountMenu`. A signed-in page carries no footer of legal links.
- On the `SignInPage` states, in the row under the card.
- On a page without the account menu (a public or session-less page), in `LegalLinks` with `place='page'`.

Every legal row lists Impressum, Datenschutz and Nutzungsbedingungen, in that order. Each link carries the app's section anchor `#<app>`, as in `https://hallucinai.de/impressum#songmaker`.

Two kinds of page show no legal links: full-screen presentation views (presenter and projector), and pages that send themselves on, such as webauth's end-session page.

hopin, platform's sign-in theme and hal deviate by name:

- hopin: a running call shows no account menu, so its links stand in `LegalLinks` with `place='menu'` in the call's More menu.
- The central sign-in pages, which platform serves as its Keycloak theme, show the row inside the card, in Keycloak's card-footer slot. hal's account console shows no legal links.

## Writing the legal row by hand

An app's page that cannot render Svelte writes the same row by hand: `<nav class="legal" aria-label="Rechtliches">` holding one `<a href>` per link in that order, with no separator characters. The accessible name, not printed, is the kit's `legalLinks.name` in the page's language ("Rechtliches" in de, "Legal" in en), as in `LegalLinks`'s `<nav>`. The row then gets its look from `design.css`, as the component's does; the menu form (`legal menu`) is the kit's own and is not offered. The page keeps the row's spacing and placement relative to its neighbours.

```html
<nav class="legal" aria-label="Rechtliches"><a href="https://hallucinai.de/impressum#songmaker">Impressum</a><a href="https://hallucinai.de/datenschutz#songmaker">Datenschutz</a><a href="https://hallucinai.de/nutzungsbedingungen#songmaker">Nutzungsbedingungen</a></nav>
```

A page that belongs to no single app, such as Keycloak's central sign-in pages, writes the same row with the addresses the central legal pages give it.

`LegalLinks` takes `place`: `'page'` (the default) for a row on a page, `'menu'` for the look of a row inside a menu, whose links open in a new tab.

platform's Keycloak theme takes `design.css` and the fonts from the release wheel; hal's [docs/keycloak.md](https://github.com/overnightworks/hal/blob/main/docs/keycloak.md#theme-and-language) gives the reasons for hal's deviation above.

## Drawing the sign-in card by hand

A page that cannot render Svelte draws the sign-in card with two classes, and `SignInPage` applies the same two. The classes are the look and only the look; the page arranges the card's content, the card's width and its buttons. `sign-in-card` goes on the element that holds the card: its padding, border, radius, background, and the family's body font and text colour. `sign-in-action` goes on a link or a button inside it, with `primary` for the one way forward and `secondary` for a way out: the button in the display font, centred, in the accent colour for `primary` and outlined for `secondary`, with the family's focus ring. The words are the kit's sign-in words in the page's language, as in [Sign-in wording](#sign-in-wording).

The classes arrange neither the card nor what it holds, so the card works as the element of any templated page, whose wrappers, forms and buttons are the page's own. A card takes the width of its container and its children flow as they would anywhere; an action is an inline box that takes the width of its label and wraps a long one. Written as plain elements, a card with a form and two actions side by side:

```html
<main class="sign-in-card">
  <div><h1>Anmelden</h1></div>
  <div>
    <form action="/login" method="post">
      <div><label for="name">Name</label> <input id="name" name="name" /></div>
      <div>
        <a class="sign-in-action primary" href="/login">Anmelden</a>
        <button class="sign-in-action secondary" type="button">In einem Tab öffnen</button>
      </div>
    </form>
  </div>
</main>
```

A page that wants the card narrower, the text centred or the actions as wide as the card says so in its own rules or in a `style` attribute on the elements involved, for example `style="width: 340px; max-width: 100%"` on the card.

The classes read `--primary`, `--accent` and `--on-accent`, [the app colour](#what-it-leaves-to-each-product), and work without it. The card holds no heading style: `h1` takes the heading rule above, and the page sets the size it wants. The wordmark above the heading, the grid and the glows behind the card, the failure banner and the signing-in states are `SignInPage`'s own and are not offered. The page keeps the card's placement on the page.

## What it leaves to each product

- **Wording.** The kit's catalogs carry the components' words and the app's catalogs every other string; the stylesheet has none. Only the wording lists above that say so are ruled here.
- **Page layout and markup.** App bar, page structure, forms and any markup outside the components stay in the product, as do the legal row's spacing and placement around it. A product keeps its own selectors off the legal row: a rule that reaches the row or its links through an ancestor (`.top nav a`, say) can change the kit's look.
- **The app colour.** `--primary`, `--accent` and `--on-accent`; `design.css` defines none of them, and an app that sets `--accent` also sets `--on-accent`. `SignInPage`, `AccountMenu` and the classes `sign-in-card` and `sign-in-action` work without them: where `--accent` is unset they show `--text` in its place and `--bg` in place of `--on-accent`, and where `--primary` is unset they show `--accent`, or `--text` without that too. The stand-in takes the ink of the region the part stands in. `HearingSwitch`, `EarMark` and `HelperChat` still need `--accent`: `HearingSwitch` draws its on state, `EarMark` its ring, and `HelperChat` its Send button and the person's bubbles in it, `HelperChat` with `--on-accent`.
- **Meaning that differs.** State words (reachable vs ready vs active) and which state a domain shows.
