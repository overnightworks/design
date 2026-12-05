import { render } from 'svelte/server';
import { describe, expect, it } from 'vitest';
import AccountMenu from './AccountMenu.svelte';
import { furtherLanguages } from '../testing/index.ts';
import { languages, loadWords, sourceLanguage } from './words/index.ts';

describe('AccountMenu server-rendered', () => {
	it('logs out through a script-free post form when it has a logOutAction', async () => {
		const words = await loadWords(sourceLanguage);
		const { body, head } = render(AccountMenu, {
			props: {
				name: 'Felix',
				accountHref: 'https://account.example/me',
				onAccountOpen: () => {},
				appRows: [],
				legalLinks: [],
				logOutAction: '/logout',
				theme: { choice: 'dark', onChange: () => {} },
				words
			}
		});
		const form = /<form\b([^>]*)>(.*?)<\/form>/s.exec(body);
		expect(form?.[1]).toMatch(/method="post"/);
		expect(form?.[1]).toMatch(/action="\/logout"/);
		expect(form?.[2]).toMatch(
			new RegExp(`<button\\b[^>]*type="submit"[^>]*>.*${words['account.logOut']}</button>`, 's')
		);
		expect(form?.[2]).not.toMatch(/<input\b/);
		for (const key of ['account.theme', 'account.followSystem', 'account.light', 'account.dark'] as const) {
			expect(body).toContain(words[key]);
		}
		expect(body).not.toMatch(/<script\b|onclick/);
		expect(head).not.toMatch(/<script\b/);
		expect(body).not.toMatch(/role="alert"/);
	});

	it.each([sourceLanguage, ...furtherLanguages(languages, sourceLanguage)])('names the legal row in the %s words', async (language) => {
		const words = await loadWords(language);
		const { body } = render(AccountMenu, {
			props: {
				name: 'Felix',
				accountHref: 'https://account.example/me',
				onAccountOpen: () => {},
				appRows: [],
				legalLinks: [{ label: 'Imprint', href: '/imprint' }],
				logOutAction: '/logout',
				words
			}
		});
		expect(body).toContain(`<nav class="legal menu" aria-label="${words['legalLinks.name']}">`);
	});
});
