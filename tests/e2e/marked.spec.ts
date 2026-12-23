import { assertRenderPass } from 'overnightworks-design/testing';
import { expect, test } from './coverage.ts';
import { consumerNames, consumerTitle, origin, useConsumer, widths } from './build-consumer.ts';

const sentence =
	'Retire 3 takes of this recording; read the full retention rules for recordings before you confirm.';
const linkName = 'the full retention rules for recordings';

for (const consumer of consumerNames) {
	test.describe(consumerTitle('a marked sentence', consumer), () => {
		const { route } = useConsumer(consumer, { words: false });

		for (const width of widths) {
			test(`reads as running text with a reachable link at ${width} px`, async ({ page }) => {
				await page.setViewportSize({ width, height: 800 });
				await route(page.context());
				await page.goto(`${origin}/?marked`);

				const paragraph = page.locator('#sentence');
				expect(await paragraph.evaluate((node) => node.textContent)).toBe(sentence);
				await expect(paragraph.locator('strong')).toHaveText('3 takes');

				const link = page.getByRole('link', { name: linkName });
				await expect(link).toHaveAttribute('href', '/retention');
				await page.keyboard.press('Tab');
				await expect(link).toBeFocused();

				const layout = await paragraph.evaluate((node) => {
					const box = node.getBoundingClientRect();
					const inline = [...node.children].map((child) => getComputedStyle(child).display);
					return {
						inline,
						linkLines: node.querySelector('a')!.getClientRects().length,
						overflowsPage: document.documentElement.scrollWidth > document.documentElement.clientWidth,
						right: box.right,
						viewport: document.documentElement.clientWidth
					};
				});
				expect(layout.inline).toEqual(['inline', 'inline']);
				expect(layout.overflowsPage).toBe(false);
				expect(layout.right).toBeLessThanOrEqual(layout.viewport);
				if (width === widths[0]) expect(layout.linkLines).toBeGreaterThan(1);
			});
		}

		test('the render pass finds the English sentence left on a German page', async ({ page }) => {
			await route(page.context());
			await page.goto(`${origin}/?marked&lang=de`);

			await expect(
				assertRenderPass(page, {
					language: 'de',
					words: { en: { 'app.retire': 'Retire {takes} of this recording; read {rules} before you confirm.' } }
				})
			).rejects.toMatchObject({ message: 'Render pass findings (de):\n- text of "en" (app.retire): p#sentence' });
		});
	});
}
