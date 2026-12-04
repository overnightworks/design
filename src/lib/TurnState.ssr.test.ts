import { render } from 'svelte/server';
import { describe, expect, it } from 'vitest';
import TurnState from './TurnState.svelte';
import { languages, loadWords, sourceLanguage } from './words/index.ts';

const furtherLanguages = languages.filter((language) => language !== sourceLanguage);

describe('TurnState server-rendered in the source language', () => {
	const language = sourceLanguage;

	it('renders no markup without an outcome', async () => {
		const { body } = render(TurnState, { props: { outcome: undefined, words: await loadWords(language) } });
		expect(body).not.toContain('turn-state');
	});

	it('renders the word and a hidden mark without a script', async () => {
		const words = await loadWords(language);
		const { body } = render(TurnState, { props: { outcome: 'budget_spent', words } });
		expect(body).toMatch(/class="turn-state\b/);
		expect(body).toContain(words['turnState.budgetSpent']);
		expect(body).toMatch(/<svg\b[^>]*aria-hidden="true"/);
		expect(body).not.toMatch(/<script\b/);
	});

	it.each(furtherLanguages)('renders the word in the %s words', async (further) => {
		const words = await loadWords(further);
		const { body } = render(TurnState, { props: { outcome: 'budget_spent', words } });
		expect(body).toContain(words['turnState.budgetSpent']);
	});
});
