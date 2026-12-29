import type { Snippet } from 'svelte';
import type { TurnOutcome } from './turn-outcome.js';
import type { Words as KitWords } from './words/de.js';

/**
 * How a kit component logs out, in one of two forms.
 * With `onLogOut`, the button calls it and an optional `logOutFailure` text shows as an alert.
 * With `logOutAction`, a URL, the button submits a plain same-origin POST form to it: no script,
 * no token, no alert, so it works on a page prerendered with `csr = false`.
 */
export type LogOut =
	| { onLogOut: () => void; logOutFailure?: string; logOutAction?: never }
	| { logOutAction: string; onLogOut?: never; logOutFailure?: never };

/**
 * The five sign-in states: `signed-out` and `login-failed` link to `signInHref`
 * (`login-failed` adds a failure banner, as an alert); `no-access` logs out in either `LogOut` form,
 * or shows no log-out action when the app passes none (inside a call's frame).
 * `signed-out` may carry `onSignIn`, called by a plain click on "Log in" instead of following the link
 * (an app opens the sign-in in a separate window), and `unfinished`, which shows that a sign-in did not finish.
 * `signing-in` shows that the sign-in runs in the other window and links to `tabHref`, which opens the app in a tab.
 * `window-blocked` shows that the browser blocked that window and offers only the same link to `tabHref`.
 * Their words come from the kit's catalogs and are listed in docs/stylesheet.md.
 */
export type SignInState =
	| { page: 'signed-out'; signInHref: string; onSignIn?: () => void; unfinished?: true }
	| { page: 'signing-in'; tabHref: string }
	| { page: 'window-blocked'; tabHref: string }
	| ({ page: 'no-access' } & LogOut)
	| { page: 'no-access'; onLogOut?: never; logOutAction?: never; logOutFailure?: never }
	| { page: 'login-failed'; signInHref: string };

/** One entry of the legal row; the row keeps the given order and renders one link per entry, even when two share an href. */
export interface LegalLink {
	label: string;
	href: string;
}

/** `page` links open in the same tab unless `newTab` is set; `menu` is the row inside `AccountMenu`, whose links open in a new tab. */
export type LegalLinksPlace = 'page' | 'menu';

/**
 * Props of `LegalLinks`, a `<nav>` of the given links; an empty list renders nothing.
 * `words` names the row for assistive technology.
 * `newTab` opens a `page` row's links in a new tab with the same look.
 * The look comes from `design.css`, not from the component.
 */
export type LegalLinksProps =
	| { links: readonly LegalLink[]; words: KitWords; place?: 'page'; newTab?: boolean }
	| { links: readonly LegalLink[]; words: KitWords; place: 'menu'; newTab?: never };

/** The effective choice, never the resolved colour. */
export type ThemeChoice = 'follow-system' | 'light' | 'dark';

/**
 * The theme radios are controlled: the checked radio always equals `choice`,
 * so an app that does not take the reported pick sees the radio snap back.
 * The component stores nothing and writes no `data-theme`; the effective theme stays with the app.
 */
export interface ThemeRows {
	choice: ThemeChoice;
	/** Called only when a different radio is selected. */
	onChange: (choice: ThemeChoice) => void;
}

/** A row the app adds to the account panel, rendered above Theme. */
export interface AppRow {
	label: string;
	onSelect: () => void;
}

/**
 * The account panel: the name as a link to the account, the app's rows, an optional theme row,
 * the log-out button and the legal row. The kit owns the panel and its rows, which are taller
 * on a touch screen. It stores, fetches and closes nothing.
 */
export type AccountMenuProps = {
	/** The signed-in person's name; it keeps the case it was typed in. */
	name: string;
	/** The name links here and opens it in a new tab. */
	accountHref: string;
	/** The name link was activated. */
	onAccountOpen: () => void;
	/** Rendered above Theme; an empty list renders none. */
	appRows: readonly AppRow[];
	/** Absent renders no Theme row and writes nothing about the theme. */
	theme?: ThemeRows;
	/** An empty list shows no legal row. */
	legalLinks: readonly LegalLink[];
	/** The kit's words in the page's language, from `loadKitWords`. */
	words: KitWords;
} & LogOut;

/**
 * The sign-in page. The sign-in link carries `data-sveltekit-reload`, and the glow follows the theme.
 * It stores, fetches and closes nothing.
 */
export interface SignInPageProps {
	/** The page title. */
	appName: string;
	state: SignInState;
	/** An empty list shows no legal row. */
	legalLinks: readonly LegalLink[];
	/** Opens the legal row's links in a new tab, for a page shown inside another app's frame. */
	legalLinksNewTab?: boolean;
	/** The kit's words in the page's language, from `loadKitWords`. */
	words: KitWords;
}

export type { TurnOutcome };

/**
 * The mark and the kit's word for a stated turn outcome, meant to sit beside an agent's name. Without an
 * outcome it renders nothing. It holds no state and no timer: the app passes the last stated value and
 * drops it when the agent's seat ends.
 */
export interface TurnStateProps {
	outcome: TurnOutcome | undefined;
	/** The kit's words in the page's language, from `loadKitWords`. */
	words: KitWords;
}

/**
 * How a call ended without a seat: the invitation ran out, the agent is busy, its owner is away, or
 * someone present has said no to agents.
 */
export type AgentControlOutcome = 'no-answer' | 'busy' | 'owner-absent' | 'not-everyone-agreed';

/**
 * One row of the agent control. `inviting` is a call under way, `here` an agent in the place and
 * `ended` a call that ended without a seat: the row shows its `outcome` in place of the waiting
 * text for a few seconds, then draws like an `available` row when it `callsAgain` and is not drawn
 * otherwise. The control remembers, per page, which outcome of a row it has shown and does not show
 * it again until it draws that row in another state or the row carries a different outcome.
 */
export type AgentRow = {
	/** Opaque and minted by the app; the kit hands it back to `onCall` and `onSendAway`. */
	key: string;
	/** Shown as given. */
	name: string;
} & (
	| { state: 'available' | 'inviting' }
	| {
			state: 'here';
			/** The stated reason the agent's turns at the place do not answer; absent shows nothing extra. */
			turnState?: TurnOutcome;
	  }
	| {
			state: 'ended';
			outcome: AgentControlOutcome;
			/**
			 * Whether the agent may be called again once the outcome has shown. The value is the agents
			 * service's fact: the app passes it on and computes nothing of its own.
			 */
			callsAgain: boolean;
	  }
);

/**
 * Why a call or a send-away was refused. Every reason serves both actions, except
 * `not-everyone-agreed`, which only refuses a call.
 */
export type AgentControlRefusal =
	| 'not-allowed'
	| 'owner-absent'
	| 'place-full'
	| 'agent-unavailable'
	| 'try-again'
	| 'not-everyone-agreed';

/**
 * The panel of rows with which a person calls an agent into a place and asks it to leave again:
 * each row leads with `AiMark`, then the name, then one action, the waiting text or the outcome of a
 * call. Trigger and popover stay with the app. The control holds no state of the call: the app sets
 * `rows` and `refusal` and clears them; its one timer only ends the display of an outcome, and the
 * app keeps no bookkeeping of outcomes shown. Asking to leave takes effect at once, with no confirm step.
 */
export interface AgentControlProps {
	/**
	 * A list with no drawn row, because it is empty or each of its rows is an `ended` row that does
	 * not call again and has shown its outcome, draws only the empty sentence, or only the refusal
	 * when one is set. The sentence is `agent.placeFull` when `full` is set, `agent.empty` otherwise.
	 * Rows are drawn in the given order.
	 */
	rows: readonly AgentRow[];
	/**
	 * The place holds no further agent. With no rows, the empty sentence says so instead of saying
	 * that no agent is reachable; with rows, `agent.placeFull` shows once below them. A refusal
	 * replaces the sentence, so it never stands twice. The app decides when the place is full and
	 * which rows it lists then; the sentence below rows follows the drawn rows.
	 */
	full?: boolean;
	/** Called with the row's key by the button of an `available` row. */
	onCall: (key: string) => void;
	/**
	 * Called with the row's key by the button of a `here` row. Absent, a `here` row shows the mark and the
	 * name and no action, as an `inviting` row shows no button.
	 */
	onSendAway?: (key: string) => void;
	/** Its sentence shows above the rows as an alert until the app clears it. */
	refusal?: AgentControlRefusal;
	/** The kit's words in the page's language, from `loadKitWords`. */
	words: KitWords;
}

/** What the chip switches: the agent hears the person, the person hears the agent, or the agent sees the person. */
export type HearingKind = 'hear' | 'listen' | 'see';

/**
 * One chip with a switch for an agent's hearing, drawn on a video: `hear` is the agent hearing the
 * person ("Agent may hear me"), `listen` the person hearing the agent ("I want to hear the agent"),
 * `see` the agent seeing the person: its visible label is the short word "See". Each chip is named
 * after its agent: `hear` and `listen` begin with the label they show ("Agent may hear me: Mozart"),
 * `see` with the full "Agent may see me", which contains the short word it shows, so a person using
 * speech control can say the word they read.
 * The chip holds no state: it shows `on` and, when pressed, calls `onChange` with the negated value;
 * the app sets `on` again or leaves it. The on colour is the app's `--accent`; the glass and the ink
 * are the chip's own. Where the chips stand and what a switch does stay with the app.
 * Only an on `hear` chip has a third state, not hearing: the app passes `notHearingReason`, a plain
 * sentence in the page's language that the kit shows as it is. The knob stays on and the ear shows struck
 * through; the full chip shows the reason after its label, and the chip carries it as its description and
 * title. A press still turns the chip off. The chip announces no change; whether to is the app's call.
 */
export type HearingSwitchProps = HearingSwitchBase &
	(
		| { kind: 'listen' | 'see'; on: boolean; notHearingReason?: undefined }
		| { kind: 'hear'; on: false; notHearingReason?: undefined }
		| { kind: 'hear'; on: true; notHearingReason?: string }
	);

/** What every chip takes; `on`, also the chip's `aria-checked`, and the not hearing reason depend on `kind`. */
interface HearingSwitchBase {
	/** The agent's name; the chip's accessible name ends with it. */
	agent: string;
	/** Called with the negated `on` by a press, Space or Enter. */
	onChange: (on: boolean) => void;
	/** The kit's words in the page's language, from `loadKitWords`. */
	words: KitWords;
	/**
	 * Draws only the 26 px track, the icon on its knob and the label visually hidden but still the
	 * accessible name, for a tile too narrow for the chip. Off by default; the app decides when it applies.
	 */
	compact?: boolean;
}

/**
 * The mark that shows what an agent has of a person, drawn on a video: the ear for an agent that hears them,
 * the eye for one that may see them, ringed in the app's `--accent`, and the agent's name in a small pill
 * beside it. `kind` says which: `hear`, the default, `see` or `hearAndSee`. One symbol stands in a round
 * 30 px disc, two in one upright capsule, 30 px wide and 52 px high, ear above eye. It is one image whose
 * name and title read, on the person's own tile and, naming the person, on another's: "<agent> hears you",
 * "<agent> may see you" or "<agent> hears you and may see you". "May see" is design's wording, as are all
 * words for seeing: the permission stands, the kit claims no picture is being taken.
 * With `compact` it is only the disc or capsule, under the same name and title and in the same place.
 * Passing `notHearingReason`, a plain sentence in the page's language that the kit shows as it is, draws
 * the not hearing look: the ear is struck through and soft, the pill shows the reason after the name, and the
 * name and title read "<agent> isn't hearing you right now: <reason>", or for `hearAndSee` "<agent> may see
 * you but isn't hearing you right now: <reason>". The disc of the ear alone loses its ring; the capsule keeps
 * its ring and its eye in the accent. Where one line runs out of room the reason moves to a second line of
 * the pill; the name ends in an ellipsis only where it alone is wider than the pill, and the reason wraps over
 * as many lines as it needs, never cut. The kit uses no fail colour for it and announces no change.
 * The mark's height is the larger of its symbols (30 px, or 52 px for both) and, with a reason, 4 px plus
 * 22 px per line of the pill; its width does not change.
 * The kit holds no state and the mark is never operable. The app mounts it from what the person allows the
 * agent: their hearing switch on gives a kind that hears, hearing that fails adds the reason, hearing off with
 * seeing allowed gives `see`, and neither gives no mark. The app stacks the marks of several agents, each
 * with its own state, and places them on the tile.
 * A mark of kind `see` takes no reason, so keep `kind` and `notHearingReason` in one record of this type and
 * spread it, or branch on hearing: passing a computed kind and a separate reason does not compile.
 */
export type EarMarkProps = EarMarkBase &
	(
		| {
				/** What the agent has of the person: it hears them, or hears them and may see them. */
				kind?: 'hear' | 'hearAndSee' | undefined;
				/** Why the agent does not hear the person right now; its presence, even an empty string, decides. */
				notHearingReason?: string | undefined;
		  }
		| { kind: 'see'; notHearingReason?: undefined }
	);

/** What every mark takes; the not hearing reason depends on `kind`. */
interface EarMarkBase {
	/** The agent's name; shown in the pill and named in the accessible name. A long name ends in an ellipsis. */
	agent: string;
	/** The person's name on another person's tile; absent on one's own tile. */
	person?: string;
	/** Draws only the disc or capsule, for a tile too narrow for the pill. Off by default; the app decides when it applies. */
	compact?: boolean;
	/** The kit's words in the page's language, from `loadKitWords`. */
	words: KitWords;
}

/** One part of a marked sentence, as `design-catalogs` generates it: plain text, or text under a marker name. */
export type MarkedPart<Marker extends string> = string | { readonly marker: Marker; readonly text: string };

/**
 * Props of `Marked`, a marked sentence rendered in place, with no wrapper element and no white space of its own.
 * `parts` is the list a generated entry returns; the marker names are read from it.
 * `marked` holds one snippet per marker name, called with the part, so a page writes `{#snippet strong({ text }: { text: string })}`:
 * a parameter written as a plain name compiles to a default value that no call reaches, a branch an app measuring with istanbul counts.
 * The app chooses the element.
 * A missing snippet is a type error, and so is a snippet written in place for a name the sentence lacks.
 */
export interface MarkedProps<Marker extends string> {
	parts: readonly MarkedPart<Marker>[];
	marked: { [Name in NoInfer<Marker>]: Snippet<[{ readonly text: string }]> };
}

/** Who wrote a message of a helper conversation: the person or the helper agent. */
export type HelperRole = 'user' | 'assistant';

/** One tool the helper ran during a turn: its name and the input it ran with. */
export interface HelperToolCall {
	readonly name: string;
	readonly input: Readonly<Record<string, unknown>>;
}

/**
 * The part of a message that `HelperChat` renders. An app's own message type stays assignable to it
 * and passes through `HelperChat` unchanged to the snippets.
 */
export interface HelperMessage {
	readonly role: HelperRole;
	/** Already shaped by the app; shown as written, with line breaks kept. */
	readonly text: string;
	readonly toolCalls?: readonly HelperToolCall[];
}

/** Whether the conversation's earlier messages are there: `loading` and `failed` show instead of the list. */
export type HelperHistory =
	| { readonly state: 'ready' }
	| { readonly state: 'loading' }
	| { readonly state: 'failed'; readonly failure: string };

/**
 * A pick list the composer's field offers, such as people to mention. Present means the field offers one;
 * `open` says whether it shows. The part draws the list, its options and its empty line and gives the field
 * `aria-autocomplete`, `aria-controls` and, while the list is open with an active key, `aria-activedescendant`.
 * The app keeps the candidates, their order and content, the open state, the active key and the keys that
 * move and pick, through `onComposerKeydown`. The part stores and closes nothing: a read-only field offers no list.
 */
export interface HelperPick {
	/** The list's accessible name. */
	readonly label: string;
	/** Whether the list shows. */
	readonly open: boolean;
	/** The candidates in order; a key names a candidate, never its position, and is unique among them. */
	readonly keys: readonly string[];
	/** The key that Enter would pick: one of `keys`, or none. */
	readonly active: string | undefined;
	/** The content of the option with this key. */
	readonly option: Snippet<[string]>;
	/** The line shown while the list is open with no candidates. */
	readonly empty: string;
	/** A pointer press on the option with this key. */
	readonly onPick: (key: string) => void;
	/** Escape in the field, or the field losing focus, while the list is open: the app closes the list. */
	readonly onDismiss: () => void;
}

/**
 * The conversation a person has with an app's helper agent, drawn from props alone: the messages with
 * the helper's tool-call rows, the answer as it grows, the thinking line and the composer. The part holds
 * no fetch, no store and no app data, rules or page layout. The app places its header and notice before it
 * and owns the turn, the network and the scroll memory.
 *
 * The composer is controlled through `draft` and `onDraft`. Enter sends and Shift+Enter makes a new line;
 * a plain Enter is always cancelled, also while a turn runs, while the draft is empty and while the chat is
 * read-only, and nothing is sent during IME composition. `onComposerKeydown` runs first, and its
 * `preventDefault()` stops the send. With `composerPick`, Escape (not cancelled by the app, not during IME
 * composition) and the field's blur call `onDismiss` while the list is open. The part's own colours come from `design.css` tokens and the app's
 * `--accent` and `--on-accent`.
 */
export interface HelperChatProps<Message extends HelperMessage> {
	messages: readonly Message[];
	/** A turn runs: the last helper message is the growing answer, and Send is off. */
	running: boolean;
	history: HelperHistory;
	/** The helper's name, the gap in the thinking line and in the composer's label. */
	helperName: string;
	/** Shown while the conversation is empty. */
	emptyHint: string;
	placeholder: string;
	/** The composer's text. */
	draft: string;
	/** Called with the field's text and its caret on every edit; the app sets `draft` again. */
	onDraft: (draft: string, caret: number) => void;
	/** Called with the trimmed draft, never empty, never while `running` or read-only. */
	onSend: (text: string) => void;
	/** Runs before the part handles the key; its `preventDefault()` stops the send. */
	onComposerKeydown?: (event: KeyboardEvent) => void;
	/** Present means read-only: a banner above the composer, and the composer disabled. */
	readOnly?: Snippet;
	/** The app's problem line, shown after the message it belongs to. */
	problemLine?: Snippet<[{ readonly message: Message; readonly index: number }]>;
	/** The target of a tool call, shown after its "ran tool" line. */
	toolCallTarget?: Snippet<[{ readonly call: HelperToolCall; readonly message: Message }]>;
	/** The title attribute of a tool-call row, such as the input as JSON. */
	toolCallTitle?: (call: HelperToolCall) => string;
	/** The pick list the field offers, such as people to mention; the part draws it above the field. */
	composerPick?: HelperPick;
	/** Between the banner and the composer: a bar of tags. */
	composerTop?: Snippet;
	/**
	 * The message list's element, for the app's scroll memory. The kit keeps a conversation that sits at its end
	 * at its end when the composer resizes (the pick list opening or closing), so an app that follows the end
	 * itself keeps one decider.
	 */
	list?: HTMLElement;
	/** Called when the message list scrolls. */
	onListScroll?: () => void;
	/** The kit's words in the page's language, from `loadKitWords`. */
	words: KitWords;
}
