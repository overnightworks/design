import { expect, test } from './coverage.ts';
import type { Locator, Page } from '@playwright/test';
import type { KitLanguage, KitWords } from 'overnightworks-design';
import { colorSchemes, consumerNames, consumerTitle, languages, useConsumer, widths } from './build-consumer.ts';
import { resolveStyle } from './probe.ts';

const longName = 'Leonardo da Vinci, the long-named painter and inventor';

/** The part has no role: it is found by the kit's word for any of its four outcomes. */
function turnStatesIn(scope: Page | Locator, words: KitWords): Locator {
	return (['turnState.notEnabled', 'turnState.busy', 'turnState.budgetSpent', 'turnState.unavailable'] as const)
		.map((key) => scope.getByText(words[key], { exact: true }))
		.reduce((found, next) => found.or(next));
}

for (const consumer of consumerNames) {
	test.describe(consumerTitle('the turn state', consumer), () => {
		const { wordsOf, open: openAt } = useConsumer(consumer);

		async function open(page: Page, variant: string, language: KitLanguage = 'en'): Promise<void> {
			await openAt(page, `turn=${variant}`, language);
			await expect(turnStatesIn(page, wordsOf[language]).first()).toBeVisible();
		}

		for (const language of languages) {
			test(`words each stated outcome in the ${language} words and draws nothing for an unstated one`, async ({ page }) => {
				await open(page, 'alone', language);
				const words = wordsOf[language];
				const parts = turnStatesIn(page, words);
				await expect(parts).toHaveText([
					words['turnState.notEnabled'],
					words['turnState.busy'],
					words['turnState.budgetSpent'],
					words['turnState.unavailable']
				]);
				await expect(page.locator('.turn-stage > div').last()).toBeEmpty();
				await expect(parts.first().locator('svg')).toHaveAttribute('aria-hidden', 'true');
			});
		}

		for (const language of languages) {
			test(`lays the word under the mark, centred, when its container cannot hold both, and nothing overflows, in the ${language} words`, async ({ page }) => {
				await open(page, 'tight', language);
				const parts = turnStatesIn(page, wordsOf[language]);
				await expect(parts).toHaveCount(4);
				for (const part of await parts.all()) {
					const mark = (await part.locator('svg').boundingBox())!;
					const word = await part.evaluate((node) => {
						const range = document.createRange();
						const text = [...node.childNodes].find((child) => child.nodeType === Node.TEXT_NODE)!;
						range.selectNodeContents(text);
						return range.getBoundingClientRect();
					});
					expect(word.top).toBeGreaterThanOrEqual(mark.y + mark.height);
					expect(Math.abs(mark.x + mark.width / 2 - (word.left + word.width / 2))).toBeLessThan(1);
					expect(mark.width).toBe(mark.height);
					expect(await part.evaluate((node) => node.scrollWidth <= node.clientWidth && node.parentElement!.scrollWidth <= node.parentElement!.clientWidth)).toBe(true);
				}
			});
		}

		for (const language of languages) {
			test(`wraps the word at its spaces, each line centred under the mark, when it alone is wider than its container, and nothing overflows, in the ${language} words`, async ({ page }) => {
				await open(page, 'wrapped', language);
				const words = wordsOf[language];
				const parts = turnStatesIn(page, words);
				await expect(parts).toHaveText([
					words['turnState.notEnabled'],
					words['turnState.busy'],
					words['turnState.budgetSpent'],
					words['turnState.unavailable']
				]);
				for (const part of await parts.all()) {
					const box = (await part.boundingBox())!;
					const mark = (await part.locator('svg').boundingBox())!;
					const lines = await part.evaluate((node) => {
						const range = document.createRange();
						const text = [...node.childNodes].find((child) => child.nodeType === Node.TEXT_NODE)!;
						range.selectNodeContents(text);
						return [...range.getClientRects()].map(({ left, right, top }) => ({ left, right, top }));
					});
					expect(lines.length).toBeGreaterThan(1);
					for (const line of lines) {
						expect(line.top).toBeGreaterThanOrEqual(mark.y + mark.height);
						expect(line.left).toBeGreaterThanOrEqual(box.x);
						expect(line.right).toBeLessThanOrEqual(box.x + box.width);
						expect(Math.abs(mark.x + mark.width / 2 - (line.left + line.right) / 2)).toBeLessThan(1.5);
					}
					expect(await part.evaluate((node) => node.scrollWidth <= node.clientWidth && node.parentElement!.scrollWidth <= node.parentElement!.clientWidth)).toBe(true);
				}
			});
		}

		for (const colorScheme of colorSchemes) {
			for (const width of widths) {
				test(`paints the part in the muted ink on one line, in ${colorScheme} at ${width} px`, async ({ page }) => {
					await page.emulateMedia({ colorScheme });
					await page.setViewportSize({ width, height: 800 });
					await open(page, 'alone');
					const tokens = await resolveStyle(page, { color: 'var(--text-muted)' }, ['color']);
					const part = turnStatesIn(page, wordsOf.en).first();
					await expect(part).toHaveCSS('color', tokens.color);
					const box = (await part.boundingBox())!;
					const markBox = (await part.locator('svg').boundingBox())!;
					expect(markBox.width).toBeGreaterThan(0);
					expect(box.height).toBeLessThan(2 * markBox.height);
				});

				test(`keeps the part whole and the leave button inside the row beside a long name, in ${colorScheme} at ${width} px`, async ({ page }) => {
					await page.emulateMedia({ colorScheme });
					await page.setViewportSize({ width, height: 800 });
					await open(page, 'here');
					const rows = page.getByRole('listitem');
					await expect(rows).toHaveCount(3);

					const long = rows.nth(1);
					const name = long.getByText(longName, { exact: true });
					await expect(name).toHaveCSS('text-overflow', 'ellipsis');
					expect(await name.evaluate((node) => node.scrollWidth > node.clientWidth)).toBe(true);
					const part = turnStatesIn(long, wordsOf.en);
					const partBox = (await part.boundingBox())!;
					const rowBox = (await long.boundingBox())!;
					expect(partBox.x).toBeGreaterThanOrEqual(rowBox.x);
					expect(partBox.x + partBox.width).toBeLessThanOrEqual(rowBox.x + rowBox.width);
					expect(await part.evaluate((node) => node.scrollWidth <= node.clientWidth)).toBe(true);
					const rowInnerRight = await long.evaluate((node) => {
						const box = node.getBoundingClientRect();
						return box.right - parseFloat(getComputedStyle(node).paddingRight);
					});
					for (const row of [rows.first(), long]) {
						const rowPart = (await turnStatesIn(row, wordsOf.en).boundingBox())!;
						const button = (await row.getByRole('button').boundingBox())!;
						const clearOfPart = rowPart.x + rowPart.width <= button.x || rowPart.y + rowPart.height <= button.y;
						expect(clearOfPart).toBe(true);
						expect(button.x + button.width).toBeLessThanOrEqual(rowInnerRight);
					}
					expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);

					await expect(turnStatesIn(rows.nth(2), wordsOf.en)).toHaveCount(0);
					await expect(turnStatesIn(rows.first(), wordsOf.en)).toHaveText(wordsOf.en['turnState.busy']);
				});
			}
		}
	});
}
