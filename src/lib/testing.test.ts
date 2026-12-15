import { describe, expect, it } from 'vitest';
import { assertRenderPass, type RenderPassPage } from './testing.ts';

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
		expect(asked[0]).toMatchObject({ language: 'de', root: null, allowOverflow: [] });
		expect(asked[0].keys).toEqual(expect.arrayContaining(['account.logOut', 'board.title']));
	});

	it('hands the root and the regions allowed to overflow to the check', async () => {
		const { page, asked } = pageFinding([]);

		await assertRenderPass(page, { language: 'en', root: '#view', allowOverflow: ['.table'] });

		expect(asked[0]).toMatchObject({ root: '#view', allowOverflow: ['.table'] });
	});

	it('raises one error that lists every finding', async () => {
		const { page } = pageFinding(['catalog key account.logOut: p#a', 'function source: p#b']);

		await expect(assertRenderPass(page, { language: 'en' })).rejects.toThrow(
			'Render pass findings (en):\n- catalog key account.logOut: p#a\n- function source: p#b'
		);
	});
});
