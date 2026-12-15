import { describe, expect, it } from 'vitest';
import { assertRenderPass, type RenderPassPage } from './testing.ts';
import { templates } from './words/templates.js';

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
	it("hands the kit's words, the app's own words and keys and the regions to the check, each whole and apart", async () => {
		const { page, asked } = pageFinding([]);
		const own = { en: { 'board.title': 'Board', 'board.seats': { one: 'One seat', other: '{count} seats' } } };

		await assertRenderPass(page, {
			language: 'de',
			keys: ['board.title'],
			words: own,
			root: '#view',
			allowOverflow: ['.stamp'],
			allowOverflowWithContent: ['.table'],
			userContent: ['.song']
		});

		expect(asked).toEqual([
			{
				language: 'de',
				keys: ['board.title'],
				kitWords: templates,
				words: own,
				root: '#view',
				allowOverflow: ['.stamp'],
				allowOverflowWithContent: ['.table'],
				userContent: ['.song']
			}
		]);
	});

	it('checks the whole page with no words, regions or keys of its own by default', async () => {
		const { page, asked } = pageFinding([]);

		await assertRenderPass(page, { language: 'de' });

		expect(asked).toEqual([
			{ language: 'de', keys: [], kitWords: templates, words: {}, root: null, allowOverflow: [], allowOverflowWithContent: [], userContent: [] }
		]);
	});

	it('raises one error that lists every finding', async () => {
		const { page } = pageFinding(['catalog key account.logOut: p#a', 'function source: p#b']);

		await expect(assertRenderPass(page, { language: 'en' })).rejects.toThrow(
			'Render pass findings (en):\n- catalog key account.logOut: p#a\n- function source: p#b'
		);
	});
});
