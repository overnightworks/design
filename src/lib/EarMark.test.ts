import { flushSync, mount } from 'svelte';
import { SvelteMap } from 'svelte/reactivity';
import { describe, expect, it } from 'vitest';
import EarMark from './EarMark.svelte';
import { mountInDocument } from '../support/mountInDocument.ts';
import type { EarMarkProps } from './types.ts';
import { loadWords } from './words/index.ts';

const en = await loadWords('en');
const de = await loadWords('de');

function baseProps(overrides: Partial<EarMarkProps> = {}): EarMarkProps {
	return { agent: 'Mozart', words: en, ...overrides };
}

async function render(overrides: Partial<EarMarkProps> = {}): Promise<HTMLElement> {
	const target = await mountInDocument((into) => mount(EarMark, { target: into, props: baseProps(overrides) }));
	return target.querySelector<HTMLElement>('[role="img"]')!;
}

describe('the mark', () => {
	it('is one image, named and titled alike', async () => {
		const mark = await render();
		expect(mark.parentElement?.querySelectorAll('[role="img"]')).toHaveLength(1);
		expect(mark.getAttribute('aria-label')).toBe(mark.getAttribute('title'));
		expect(mark.hasAttribute('aria-labelledby')).toBe(false);
	});

	it('names the agent as hearing the person on their own tile', async () => {
		const mark = await render({ agent: 'Mozart' });
		expect(mark.getAttribute('aria-label')).toBe(en['hearing.agentHearsYou']({ agent: 'Mozart' }));
	});

	it('names the agent as hearing the other person on another tile', async () => {
		const mark = await render({ agent: 'Mozart', person: 'Anna' });
		expect(mark.getAttribute('aria-label')).toBe(en['hearing.agentHearsPerson']({ agent: 'Mozart', name: 'Anna' }));
	});

	it('shows the agent name as a pill and no other text', async () => {
		const mark = await render({ agent: 'Mozart', person: 'Anna' });
		expect(mark.textContent?.trim()).toBe('Mozart');
	});

	it('hides the ear drawing from assistive technology', async () => {
		const mark = await render();
		const drawings = mark.querySelectorAll('svg');
		expect(drawings).toHaveLength(1);
		expect(drawings[0].getAttribute('aria-hidden')).toBe('true');
	});

	it('gives each of two marks its own agent name', async () => {
		const first = await render({ agent: 'Mozart' });
		const second = await render({ agent: 'Bach' });
		expect(first.getAttribute('aria-label')).toContain('Mozart');
		expect(second.getAttribute('aria-label')).toContain('Bach');
	});
});

describe('compact', () => {
	it.each<[string, Partial<EarMarkProps>]>([
		['on one tile of its own', {}],
		['on another person tile', { person: 'Anna' }],
		['while not hearing', { notHearingReason: 'busy' }]
	])('draws only the ear, under the same image name and title as the full mark, %s', async (_scenario, overrides) => {
		const full = await render(overrides);
		const compact = await render({ ...overrides, compact: true });
		expect(compact.getAttribute('role')).toBe('img');
		expect(compact.getAttribute('aria-label')).toBe(full.getAttribute('aria-label'));
		expect(compact.getAttribute('title')).toBe(full.getAttribute('title'));
		expect(compact.textContent?.trim()).toBe('');
		expect(compact.querySelectorAll('svg')).toHaveLength(1);
	});
});

describe('not hearing', () => {
	const reason = 'The speech service is busy.';

	it.each<[string, Partial<Extract<EarMarkProps, { kind?: 'hear' | 'hearAndSee' | undefined }>>, string]>([
		['on one tile of its own', {}, en['hearing.agentNotHearingYou']({ agent: 'Mozart', reason })],
		['on another person tile', { person: 'Anna' }, en['hearing.agentNotHearingPerson']({ agent: 'Mozart', name: 'Anna', reason })]
	])('names and titles the mark with the reason %s', async (_scenario, overrides, expected) => {
		const mark = await render({ ...overrides, notHearingReason: reason });
		expect(mark.getAttribute('aria-label')).toBe(expected);
		expect(mark.getAttribute('title')).toBe(expected);
	});

	it('shows the reason after the name in the pill', async () => {
		const mark = await render({ notHearingReason: reason });
		expect(mark.textContent?.replace(/\s+/g, ' ').trim()).toBe(`Mozart ${reason}`);
	});

	it('treats an empty reason as a reason', async () => {
		const mark = await render({ notHearingReason: '' });
		expect(mark.getAttribute('aria-label')).toBe(en['hearing.agentNotHearingYou']({ agent: 'Mozart', reason: '' }));
	});

	it('renders a reason with markup literally', async () => {
		const markup = '<b>busy</b> &amp; <script>x</script>';
		const mark = await render({ notHearingReason: markup });
		expect(mark.querySelector('b, script')).toBeNull();
		expect(mark.textContent).toContain(markup);
		expect(mark.getAttribute('aria-label')).toBe(en['hearing.agentNotHearingYou']({ agent: 'Mozart', reason: markup }));
	});

	it('restores exactly the earlier look when the reason is cleared', async () => {
		const held = new SvelteMap<string, string | undefined>([['reason', reason]]);
		const target = await mountInDocument((into) =>
			mount(EarMark, {
				target: into,
				props: {
					agent: 'Mozart',
					words: en,
					get notHearingReason() {
						return held.get('reason');
					}
				}
			})
		);
		const mark = target.querySelector<HTMLElement>('[role="img"]')!;
		expect(mark.textContent).toContain(reason);
		held.set('reason', undefined);
		flushSync();
		const plain = await render();
		expect(mark.outerHTML).toBe(plain.outerHTML);
	});
});

describe('words', () => {
	it.each<[string, Partial<EarMarkProps>, string]>([
		['on one tile of its own', {}, de['hearing.agentHearsYou']({ agent: 'Mozart' })],
		['on another person tile', { person: 'Anna' }, de['hearing.agentHearsPerson']({ agent: 'Mozart', name: 'Anna' })],
		[
			'while not hearing on its own tile',
			{ notHearingReason: 'ausgelastet' },
			de['hearing.agentNotHearingYou']({ agent: 'Mozart', reason: 'ausgelastet' })
		],
		[
			'while not hearing on another person tile',
			{ person: 'Anna', notHearingReason: 'ausgelastet' },
			de['hearing.agentNotHearingPerson']({ agent: 'Mozart', name: 'Anna', reason: 'ausgelastet' })
		]
	])('names the mark with the de words %s', async (_scenario, overrides, expected) => {
		const mark = await render({ ...overrides, words: de });
		expect(mark.getAttribute('aria-label')).toBe(expected);
		expect(mark.getAttribute('title')).toBe(expected);
	});

	it('takes an agent name that holds a gap marker as plain text', async () => {
		const mark = await render({ agent: '{name}', person: 'Anna' });
		expect(mark.getAttribute('aria-label')).toBe(en['hearing.agentHearsPerson']({ agent: '{name}', name: 'Anna' }));
	});
});

describe.each([
	['de', de],
	['en', en]
])('what an agent may see, in %s', (_language, words) => {
	const agent = 'Mozart';
	const name = 'Anna';
	const reason = 'ausgelastet';

	it.each<[string, Partial<EarMarkProps>, string]>([
		['may see on their own tile', { kind: 'see' }, words['hearing.agentMaySeeYou']({ agent })],
		['may see the other person', { kind: 'see', person: name }, words['hearing.agentMaySeePerson']({ agent, name })],
		['hears and may see on their own tile', { kind: 'hearAndSee' }, words['hearing.agentHearsAndMaySeeYou']({ agent })],
		[
			'hears and may see the other person',
			{ kind: 'hearAndSee', person: name },
			words['hearing.agentHearsAndMaySeePerson']({ agent, name })
		],
		[
			'may see but does not hear on their own tile',
			{ kind: 'hearAndSee', notHearingReason: reason },
			words['hearing.agentMaySeeNotHearingYou']({ agent, reason })
		],
		[
			'may see but does not hear the other person',
			{ kind: 'hearAndSee', person: name, notHearingReason: reason },
			words['hearing.agentMaySeeNotHearingPerson']({ agent, name, reason })
		]
	])('names and titles the mark alike, full and compact, for an agent that %s', async (_scenario, overrides, expected) => {
		const full = await render({ ...overrides, words });
		const compact = await render({ ...overrides, words, compact: true });
		for (const mark of [full, compact]) {
			expect(mark.getAttribute('aria-label')).toBe(expected);
			expect(mark.getAttribute('title')).toBe(expected);
		}
		expect(compact.textContent?.trim()).toBe('');
	});
});
