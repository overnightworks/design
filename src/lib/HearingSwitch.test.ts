import { flushSync, mount } from 'svelte';
import { SvelteMap } from 'svelte/reactivity';
import { describe, expect, it } from 'vitest';
import HearingSwitch from './HearingSwitch.svelte';
import { mountInDocument } from '../support/mountInDocument.ts';
import type { HearingKind, HearingSwitchProps } from './types.ts';
import type { Words as KitWords } from './words/de.ts';
import { loadWords } from './words/index.ts';

const en = await loadWords('en');
const de = await loadWords('de');

const nameKeys = {
	hear: 'hearing.hearSwitchName',
	listen: 'hearing.listenSwitchName',
	see: 'hearing.seeSwitchName'
} as const satisfies Record<HearingKind, keyof typeof en>;

const kinds: HearingKind[] = ['hear', 'listen', 'see'];

/** The words a chip shows, read before the agent's name is added. */
const visibleKeys = { hear: 'hearing.agentMayHearMe', listen: 'hearing.iWantToHearAgent', see: 'hearing.seeShort' } as const;

type Scenario = Partial<HearingSwitchProps>;

function propsOf(scenario: Scenario): HearingSwitchProps {
	return { kind: 'hear', on: true, onChange: () => {}, words: en, agent: 'Mozart', ...scenario };
}

async function render(scenario: Scenario = {}): Promise<HTMLButtonElement> {
	const target = await mountInDocument((into) => mount(HearingSwitch, { target: into, props: propsOf(scenario) }));
	return target.querySelector('button')!;
}

/** What the chip shows in the document, not what it only names or describes for assistive technology. */
function shownText(chip: HTMLElement): string {
	const copy = chip.cloneNode(true) as HTMLElement;
	for (const hidden of copy.querySelectorAll('[hidden]')) hidden.remove();
	return copy.textContent!.replace(/\s+/g, ' ').trim();
}

function descriptionOf(chip: HTMLElement): string {
	const ids = chip.getAttribute('aria-describedby')!.split(' ');
	return ids.map((id) => document.getElementById(id)!.textContent).join(' ');
}

describe('the chip', () => {
	it.each<[HearingKind, boolean]>([
		['hear', true],
		['hear', false],
		['listen', true],
		['listen', false],
		['see', true],
		['see', false]
	])('is one switch button that shows %s as on=%s in aria-checked', async (kind, on) => {
		const chip = await render({ kind, on });
		expect(chip.parentElement?.querySelectorAll('button')).toHaveLength(1);
		expect(chip.type).toBe('button');
		expect(chip.getAttribute('role')).toBe('switch');
		expect(chip.getAttribute('aria-checked')).toBe(String(on));
	});

	it.each(kinds)('shows the ruled word of the %s chip, without the agent', async (kind) => {
		const chip = await render({ kind });
		expect(shownText(chip)).toBe(en[visibleKeys[kind]]);
	});

	it.each(['hear', 'listen'] as const)('begins the name of the %s chip with the word it shows', async (kind) => {
		const chip = await render({ kind });
		expect(chip.getAttribute('aria-label')!.startsWith(shownText(chip))).toBe(true);
	});

	it('hides the icons and the track from assistive technology', async () => {
		const chip = await render();
		for (const svg of chip.querySelectorAll('svg')) expect(svg.getAttribute('aria-hidden')).toBe('true');
		const tracks = chip.querySelectorAll('span[aria-hidden="true"]');
		expect(tracks).toHaveLength(1);
		expect(tracks[0].textContent).toBe('');
	});

	it.each(kinds)('draws the %s icon differently when off', async (kind) => {
		const on = await render({ kind, on: true });
		const off = await render({ kind, on: false });
		expect(on.querySelector('svg')).not.toBeNull();
		expect(on.querySelector('svg')!.innerHTML).not.toBe(off.querySelector('svg')!.innerHTML);
	});
});

describe('names after its agent', () => {
	it.each(kinds.flatMap((kind) => [[kind, 'en', en] as const, [kind, 'de', de] as const]))(
		'names the %s chip with the %s words and the agent',
		async (kind, _language, words) => {
			const chip = await render({ kind, words, agent: 'Bach' });
			expect(chip.getAttribute('aria-label')).toBe(words[nameKeys[kind]]({ agent: 'Bach' }));
		}
	);

	it.each(kinds)('takes an agent name that holds a gap marker as plain text on the %s chip', async (kind) => {
		const chip = await render({ kind, agent: '{agent}' });
		expect(chip.getAttribute('aria-label')).toBe(en[nameKeys[kind]]({ agent: '{agent}' }));
	});
});

describe('compact', () => {
	it.each(kinds)('keeps the %s chip a switch with the same name as the full chip', async (kind) => {
		const compact = await render({ kind, compact: true });
		const full = await render({ kind });
		expect(compact.getAttribute('role')).toBe('switch');
		expect(compact.getAttribute('aria-label')).toBe(full.getAttribute('aria-label'));
		expect(shownText(compact)).toBe(en[visibleKeys[kind]]);
	});

	it.each(kinds)('marks only the compact %s chip', async (kind) => {
		const compact = await render({ kind, compact: true });
		const regular = await render({ kind });
		expect(compact.classList.contains('compact')).toBe(true);
		expect(regular.classList.contains('compact')).toBe(false);
	});
});

describe('not hearing', () => {
	const reason = 'The speech service is busy.';

	it.each<[string, KitWords]>([
		['en', en],
		['de', de]
	])('stays on, under the same name, and carries the reason as its description and title in the %s words', async (_language, words) => {
		const chip = await render({ notHearingReason: reason, words });
		const plain = await render({ words });
		expect(chip.getAttribute('aria-checked')).toBe('true');
		expect(chip.getAttribute('aria-label')).toBe(plain.getAttribute('aria-label'));
		expect(descriptionOf(chip)).toBe(words['hearing.switchNotHearing']({ reason }));
		expect(chip.getAttribute('title')).toBe(words['hearing.switchNotHearing']({ reason }));
	});

	it('shows the reason after the label in the full form and not in the compact form', async () => {
		const full = await render({ notHearingReason: reason });
		const compact = await render({ notHearingReason: reason, compact: true });
		expect(shownText(full)).toBe(`${en['hearing.agentMayHearMe']} ${reason}`);
		expect(shownText(compact)).toBe(en['hearing.agentMayHearMe']);
		expect(descriptionOf(compact)).toBe(en['hearing.switchNotHearing']({ reason }));
	});

	it('draws the ear struck through as the off chip does', async () => {
		const notHearing = await render({ notHearingReason: reason });
		const off = await render({ on: false });
		expect(notHearing.querySelector('svg')!.innerHTML).toBe(off.querySelector('svg')!.innerHTML);
	});

	it('treats an empty reason as a reason', async () => {
		const chip = await render({ notHearingReason: '' });
		expect(chip.getAttribute('title')).toBe(en['hearing.switchNotHearing']({ reason: '' }));
	});

	it('renders a reason with markup literally', async () => {
		const markup = '<b>busy</b> &amp; <script>x</script>';
		const chip = await render({ notHearingReason: markup });
		expect(chip.querySelector('b, script')).toBeNull();
		expect(shownText(chip)).toContain(markup);
		expect(chip.getAttribute('title')).toBe(en['hearing.switchNotHearing']({ reason: markup }));
	});

	it('restores exactly the earlier look when the reason is cleared', async () => {
		const held = new SvelteMap<string, string | undefined>([['reason', reason]]);
		const target = await mountInDocument((into) =>
			mount(HearingSwitch, {
				target: into,
				props: {
					kind: 'hear',
					on: true,
					agent: 'Mozart',
					words: en,
					onChange: () => {},
					get notHearingReason() {
						return held.get('reason');
					}
				}
			})
		);
		const chip = target.querySelector('button')!;
		expect(chip.hasAttribute('title')).toBe(true);
		held.set('reason', undefined);
		flushSync();
		const plain = await render();
		expect(chip.outerHTML).toBe(plain.outerHTML);
		expect(target.textContent).not.toContain(reason);
	});
});
