import { describe, expect, it } from 'vitest';
import { assertRenderPass, type RenderPassPage } from './testing.ts';
import { languages, loadWords } from './words/index.js';

/** The options the expression hands to the script it carries, the one thing in it that varies with the call. */
function optionsOf(expression: string) {
	const [, options] = /\nreturn renderPass\((.*)\);\n\}\)\(\)$/s.exec(expression) ?? [];
	return JSON.parse(options);
}

/** A page that answers the check with the findings it is given and records what the check asked. */
function pageFinding(findings: string[]) {
	const asked: ReturnType<typeof optionsOf>[] = [];
	const page: RenderPassPage = {
		evaluate: async (expression) => {
			asked.push(optionsOf(expression));
			return findings;
		}
	};
	return { page, asked };
}

describe('assertRenderPass', () => {
	it('checks the kit keys and the keys of the app, over the whole page, with no region allowed to overflow', async () => {
		const { page, asked } = pageFinding([]);

		await assertRenderPass(page, { language: 'de', keys: ['board.title'] });

		expect(asked).toHaveLength(1);
		expect(asked[0]).toMatchObject({ language: 'de', root: null, allowOverflow: [], userContent: [] });
		expect(asked[0].keys).toEqual(expect.arrayContaining(['account.logOut', 'board.title']));
	});

	it('hands the kit words of every language it offers to the check', async () => {
		const { page, asked } = pageFinding([]);

		await assertRenderPass(page, { language: 'de' });

		expect(Object.keys(asked[0].words)).toEqual([...languages]);
		for (const language of languages) {
			expect(asked[0].words[language]).toContain((await loadWords(language))['account.logOut']);
		}
	});

	it("adds the app's own words, with their gaps and marked parts written as text, to the kit's of its language", async () => {
		const { page, asked } = pageFinding([]);
		const greeting = (gaps: { readonly name: string }) => `Hi ${gaps.name}`;

		await assertRenderPass(page, {
			language: 'en',
			words: { en: ['Plain', greeting, ['Ask ', { marker: 'strong', text: 'now' }, '.']] }
		});

		expect(asked[0].words.en).toEqual(expect.arrayContaining(['Plain', 'Hi {name}', 'Ask now.']));
		expect(asked[0].words.de).not.toContain('Plain');
	});

	it('refuses words of a language the kit does not offer', async () => {
		const { page, asked } = pageFinding([]);

		await expect(assertRenderPass(page, { language: 'de', words: { fr: ['Bonjour'] } })).rejects.toThrow(
			`The render pass words name the language "fr", which the kit does not offer: ${languages.join(', ')}.`
		);
		expect(asked).toHaveLength(0);
	});

	it('hands the root, the regions allowed to overflow and the regions of user content to the check', async () => {
		const { page, asked } = pageFinding([]);

		await assertRenderPass(page, { language: 'en', root: '#view', allowOverflow: ['.table'], userContent: ['.song'] });

		expect(asked[0]).toMatchObject({ root: '#view', allowOverflow: ['.table'], userContent: ['.song'] });
	});

	it('raises one error that lists every finding', async () => {
		const { page } = pageFinding(['catalog key account.logOut: p#a', 'function source: p#b']);

		await expect(assertRenderPass(page, { language: 'en' })).rejects.toThrow(
			'Render pass findings (en):\n- catalog key account.logOut: p#a\n- function source: p#b'
		);
	});
});
