import { describe, expect, it } from 'vitest';
import { assertRenderPass, type RenderPassPage } from './testing.ts';

/** A page that answers the check with the findings it is given and records what the check asked. */
function pageFinding(findings: string[]) {
	const asked: Parameters<RenderPassPage['evaluate']>[1][] = [];
	const page: RenderPassPage = {
		evaluate: async (_function, options) => {
			asked.push(options);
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
