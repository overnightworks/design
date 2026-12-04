import { render } from 'svelte/server';
import { describe, expect, it } from 'vitest';
import EarMark from './EarMark.svelte';
import { languages, loadWords, sourceLanguage } from './words/index.ts';

const furtherLanguages = languages.filter((language) => language !== sourceLanguage);

describe('EarMark server-rendered in the source language', () => {
	const language = sourceLanguage;

	it('renders the image with its name, title and pill on one own tile without a script', async () => {
		const words = await loadWords(language);
		const { body } = render(EarMark, { props: { agent: 'Mozart', words } });
		const name = words['hearing.agentHearsYou']({ agent: 'Mozart' });
		expect(body).toMatch(/role="img"/);
		expect(body).toContain(`aria-label="${name}"`);
		expect(body).toContain(`title="${name}"`);
		expect(body).toContain('>Mozart<');
		expect(body).not.toMatch(/<script\b/);
	});

	it('renders the name of the other person on another tile', async () => {
		const words = await loadWords(language);
		const { body } = render(EarMark, { props: { agent: 'Mozart', person: 'Anna', words } });
		expect(body).toContain(`aria-label="${words['hearing.agentHearsPerson']({ agent: 'Mozart', name: 'Anna' })}"`);
	});

	it.each(furtherLanguages)('renders the name of the agent in the %s words', async (further) => {
		const words = await loadWords(further);
		const { body } = render(EarMark, { props: { agent: 'Mozart', words } });
		expect(body).toContain(`aria-label="${words['hearing.agentHearsYou']({ agent: 'Mozart' })}"`);
	});
});
