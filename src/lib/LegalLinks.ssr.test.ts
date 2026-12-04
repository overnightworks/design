import { render } from 'svelte/server';
import { describe, expect, it } from 'vitest';
import LegalLinks from './LegalLinks.svelte';
import { languages, loadWords, sourceLanguage } from './words/index.ts';

const links = [{ label: 'Imprint', href: '/imprint' }];

describe('LegalLinks server-rendered', () => {
	it.each(languages)('names the row on a page and in a menu in the %s words', async (language) => {
		const words = await loadWords(language);
		const page = render(LegalLinks, { props: { links, words } }).body;
		const menu = render(LegalLinks, { props: { links, words, place: 'menu' } }).body;
		expect(page).toContain(`<nav class="legal" aria-label="${words['legalLinks.name']}">`);
		expect(menu).toContain(`<nav class="legal menu" aria-label="${words['legalLinks.name']}">`);
	});

	it('renders nothing for an empty list', async () => {
		const words = await loadWords(sourceLanguage);
		expect(render(LegalLinks, { props: { links: [], words } }).body).not.toMatch(/<nav\b/);
	});
});
