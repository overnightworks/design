import { render } from 'svelte/server';
import { describe, expect, it } from 'vitest';
import EarMark from './EarMark.svelte';
import { loadWords, sourceLanguage } from './words/index.ts';
import { furtherLanguages } from '../support/furtherLanguages.ts';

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

	it('renders the compact mark as the named disc alone', async () => {
		const words = await loadWords(language);
		const { body } = render(EarMark, { props: { agent: 'Mozart', compact: true, words } });
		expect(body).toContain(`aria-label="${words['hearing.agentHearsYou']({ agent: 'Mozart' })}"`);
		expect(body).not.toContain('>Mozart<');
	});

	it('renders the not hearing mark with its reason in the name, title and pill', async () => {
		const words = await loadWords(language);
		const reason = 'Der Sprachdienst ist ausgelastet.';
		const { body } = render(EarMark, { props: { agent: 'Mozart', person: 'Anna', notHearingReason: reason, words } });
		const name = words['hearing.agentNotHearingPerson']({ agent: 'Mozart', name: 'Anna', reason });
		expect(body).toContain(`aria-label="${name}"`);
		expect(body).toContain(`title="${name}"`);
		expect(body).toContain(reason);
	});

	it.each(furtherLanguages)('renders the name of the agent in the %s words', async (further) => {
		const words = await loadWords(further);
		const { body } = render(EarMark, { props: { agent: 'Mozart', words } });
		expect(body).toContain(`aria-label="${words['hearing.agentHearsYou']({ agent: 'Mozart' })}"`);
	});
});
