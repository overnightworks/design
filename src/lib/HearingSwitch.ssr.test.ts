import { render } from 'svelte/server';
import { describe, expect, it } from 'vitest';
import HearingSwitch from './HearingSwitch.svelte';
import type { HearingKind } from './types.ts';
import { loadWords, sourceLanguage } from './words/index.ts';
import { furtherLanguages } from '../support/furtherLanguages.ts';

const agent = 'Mozart';

describe('HearingSwitch server-rendered in the source language', () => {
	const language = sourceLanguage;

	it.each<
		[
			HearingKind,
			'hearing.agentMayHearMe' | 'hearing.iWantToHearAgent' | 'hearing.seeShort',
			'hearing.hearSwitchName' | 'hearing.listenSwitchName' | 'hearing.seeSwitchName'
		]
	>([
		['hear', 'hearing.agentMayHearMe', 'hearing.hearSwitchName'],
		['listen', 'hearing.iWantToHearAgent', 'hearing.listenSwitchName'],
		['see', 'hearing.seeShort', 'hearing.seeSwitchName']
	])('renders the %s switch with its label, its name after the agent and its state without a script', async (kind, key, nameKey) => {
		const words = await loadWords(language);
		const { body } = render(HearingSwitch, { props: { kind, on: true, onChange: () => {}, words, agent } });
		expect(body).toMatch(/<button\b[^>]*role="switch"[^>]*>/);
		expect(body).toMatch(/<button\b[^>]*aria-checked="true"[^>]*>/);
		expect(body).toContain(words[key]);
		expect(body).toContain(`aria-label="${words[nameKey]({ agent })}"`);
		expect(body).not.toMatch(/<script\b/);
	});

	it.each<[HearingKind]>([['hear'], ['listen'], ['see']])('renders the compact %s switch', async (kind) => {
		const words = await loadWords(language);
		const { body } = render(HearingSwitch, { props: { kind, on: true, onChange: () => {}, words, agent, compact: true } });
		expect(body).toMatch(/<button\b[^>]*class="[^"]*\bcompact\b/);
	});

	it('renders aria-checked false for an off switch', async () => {
		const words = await loadWords(language);
		const { body } = render(HearingSwitch, { props: { kind: 'hear', on: false, onChange: () => {}, words, agent } });
		expect(body).toMatch(/<button\b[^>]*aria-checked="false"[^>]*>/);
	});

	it('renders the not hearing switch on, with its reason as title, description and visible text', async () => {
		const words = await loadWords(language);
		const reason = 'Der Sprachdienst ist ausgelastet.';
		const { body } = render(HearingSwitch, {
			props: { kind: 'hear', on: true, onChange: () => {}, words, agent, notHearingReason: reason }
		});
		const description = words['hearing.switchNotHearing']({ reason });
		expect(body).toMatch(/<button\b[^>]*aria-checked="true"[^>]*>/);
		expect(body).toContain(`title="${description}"`);
		const describedBy = /aria-describedby="([^"]+)"/.exec(body)![1];
		expect(body).toContain(`id="${describedBy}"`);
		expect(body).toContain(description);
		expect(body).toContain(reason);
	});

	it.each(furtherLanguages)('renders the switch with its label in the %s words', async (further) => {
		const words = await loadWords(further);
		const { body } = render(HearingSwitch, { props: { kind: 'hear', on: true, onChange: () => {}, words, agent } });
		expect(body).toContain(words['hearing.agentMayHearMe']);
		expect(body).toContain(`aria-label="${words['hearing.hearSwitchName']({ agent })}"`);
	});
});
