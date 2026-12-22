import { readFileSync } from 'node:fs';
import { expect, test } from './coverage.ts';
import type { Locator, Page } from '@playwright/test';
import { colorSchemes, consumerNames, consumerTitle, origin, sourceLanguage, useConsumer, widths } from './build-consumer.ts';
import { numberOf, reportsOf, resolveStyle, touchTargetFloor } from './probe.ts';

/** Node cannot import a `.svelte` module, so the one owner's constant is read from its source. */
const outcomeMilliseconds = Number(
	/export const outcomeMilliseconds = (\d+);/.exec(
		readFileSync(new URL('../../src/lib/AgentControl.svelte', import.meta.url), 'utf8')
	)![1]
);

/** The names of the consumer page's rows. */
const mozart = 'Mozart';
const leonardo = 'Leonardo da Vinci, the long-named painter and inventor';
const michelangelo = 'Michelangelo Buonarroti, the sculptor';
const davinci = 'Leonardo da Vinci';

for (const consumer of consumerNames) {
	test.describe(consumerTitle('the agent control', consumer), () => {
		const { words, route, open: openAt } = useConsumer(consumer);
		let callMozart: string;
		let askLeonardoToLeave: string;
		test.beforeAll(() => {
			callMozart = words['agent.callLabel']({ name: mozart });
			askLeonardoToLeave = words['agent.askToLeaveLabel']({ name: leonardo });
		});

		async function open(page: Page, variant = ''): Promise<void> {
			await openAt(page, `agents=${variant}`);
			await expect(page.getByRole('button', { name: words['agent.callLabel']({ name: mozart }) })).toBeVisible();
		}

		async function openWithClockPaused(page: Page, variant: string): Promise<void> {
			await page.clock.install({ time: 0 });
			await page.clock.pauseAt(1000);
			await route(page.context());
			await page.goto(`${origin}/?agents=${variant}`);
		}

		for (const colorScheme of colorSchemes) {
			for (const width of widths) {
				test(`paints the refusal, the marks, the actions and the waiting dots in ${colorScheme} at ${width} px`, async ({
					page
				}) => {
					await page.emulateMedia({ colorScheme });
					await page.setViewportSize({ width, height: 800 });
					await open(page, 'refusal');

					const tokens = await resolveStyle(
						page,
						{
							'border-top-color': 'var(--fail)',
							'background-color': 'var(--fail-soft)',
							color: 'var(--text-muted)'
						},
						['border-top-color', 'background-color', 'color']
					);
					const alert = page.getByRole('alert');
					await expect(alert).toHaveText(words['agent.ownerAbsent']);
					await expect(alert).toHaveCSS('border-top-color', tokens['border-top-color']);
					await expect(alert).toHaveCSS('background-color', tokens['background-color']);

					const marks = page.getByText(words['aiMark.label'], { exact: true });
					await expect(marks).toHaveCount(3);
					for (const mark of await marks.all()) {
						await expect(mark).toHaveCSS('color', tokens.color);
						await expect(mark).toHaveCSS('border-top-style', 'solid');
					}
					await expect(page.getByRole('status').locator('i').first()).toBeVisible();
					await expect(page.getByRole('button', { name: callMozart })).toHaveCSS(
						'border-top-style',
						'solid'
					);
				});
			}
		}

		for (const width of widths) {
			test(`keeps every action inside the viewport with a long name at ${width} px`, async ({ page }) => {
				await page.setViewportSize({ width, height: 800 });
				await open(page);
				for (const name of [callMozart, askLeonardoToLeave]) {
					const box = (await page.getByRole('button', { name }).boundingBox())!;
					expect(box.x).toBeGreaterThanOrEqual(0);
					expect(box.x + box.width).toBeLessThanOrEqual(width);
				}
				expect(
					await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)
				).toBe(true);
			});
		}

		test.describe('with a finger at 390 px', () => {
			test.use({ hasTouch: true, isMobile: true, viewport: { width: 390, height: 800 } });

			test('every row reaches its touch floor', async ({ page }) => {
				await open(page);
				expect(await page.evaluate(() => matchMedia('(any-pointer: coarse)').matches)).toBe(true);
				const rows = await page.getByRole('listitem').all();
				expect(rows).toHaveLength(3);
				for (const row of rows) {
					expect((await row.boundingBox())!.height).toBeGreaterThanOrEqual(touchTargetFloor);
				}
			});
		});

		test.describe('with a mouse at 390 px', () => {
			test.use({ hasTouch: false, viewport: { width: 390, height: 800 } });

			test('a row stays below the touch floor', async ({ page }) => {
				await open(page);
				expect(await page.evaluate(() => matchMedia('(any-pointer: coarse)').matches)).toBe(false);
				const row = page.getByRole('listitem').first();
				expect((await row.boundingBox())!.height).toBeLessThan(touchTargetFloor);
			});
		});

		for (const colorScheme of colorSchemes) {
			test(`wraps the right side under a name that fits its own line, keeps it closer to its own name than to the next row, shows the owner-away outcome, keeps TurnState on a short name's line, and cuts only a name that does not, in ${colorScheme} at 390 px`, async ({
				page
			}) => {
				await page.emulateMedia({ colorScheme });
				await page.setViewportSize({ width: 390, height: 800 });
				await openWithClockPaused(page, 'fitting-name');
				const rows = await page.getByRole('listitem').all();
				expect(rows).toHaveLength(8);
				const nameOf = (row: Locator, text: string) => row.getByText(text, { exact: true });
				const fits = (name: Locator) => name.evaluate((node) => node.scrollWidth <= node.clientWidth);
				const wrapped = rows.slice(0, 7);
				const names = [...wrapped.map((_, index) => (index === 6 ? davinci : michelangelo)), leonardo];
				const sideOf = (row: Locator) => row.locator('button, [role="status"]').first();
				for (const [index, row] of wrapped.entries()) {
					const name = nameOf(row, names[index]);
					expect(await fits(name)).toBe(true);
					const [nameBox, sideBox, rowBox] = [await name.boundingBox(), await sideOf(row).boundingBox(), await row.boundingBox()];
					expect(sideBox!.y).toBeGreaterThanOrEqual(nameBox!.y + nameBox!.height);
					expect(rowBox!.x + rowBox!.width - (sideBox!.x + sideBox!.width)).toBeLessThanOrEqual(16);
					const nextName = (await nameOf(rows[index + 1], names[index + 1]).boundingBox())!;
					const gapToOwnName = sideBox!.y - (nameBox!.y + nameBox!.height);
					const gapToNextName = nextName.y - (sideBox!.y + sideBox!.height);
					expect(gapToNextName).toBeGreaterThanOrEqual(gapToOwnName + (nameBox!.y - rowBox!.y));
				}
				const ownerAway = wrapped[4].getByRole('status');
				await expect(ownerAway).toHaveText(words['agent.ownerAbsent']);
				const here = wrapped[5].getByRole('button', { name: words['agent.askToLeaveLabel']({ name: michelangelo }) });
				await expect(here).toBeVisible();
				const hereTurn = wrapped[6];
				const turnState = hereTurn.getByText(words['turnState.busy'], { exact: true });
				const [turnBox, hereNameBox] = [await turnState.boundingBox(), await nameOf(hereTurn, davinci).boundingBox()];
				expect(turnBox!.y).toBeLessThan(hereNameBox!.y + hereNameBox!.height);
				expect(turnBox!.y + turnBox!.height).toBeGreaterThan(hereNameBox!.y);
				const cut = nameOf(rows[7], leonardo);
				expect(await fits(cut)).toBe(false);
				await expect(cut).toHaveCSS('text-overflow', 'ellipsis');
				await expect(rows[7].getByRole('button', { name: words['agent.askToLeaveLabel']({ name: leonardo }) })).toBeVisible();
			});
		}

		test('sizes the AI mark by the control, not by the font size of its place', async ({ page }) => {
			await open(page);
			const mark = page.getByText(words['aiMark.label'], { exact: true }).first();
			const size = () => mark.evaluate((node) => parseFloat(getComputedStyle(node).fontSize));
			const before = await size();
			await page.getByRole('list').evaluate((list) => {
				list.closest('div')!.style.fontSize = '24px';
			});
			expect(await size()).toBe(before);
		});

		test('reports the key of a call and of a send-away once each and keeps the page', async ({ page }) => {
			await open(page);
			await page.getByRole('button', { name: callMozart }).click();
			expect(await reportsOf(page)).toEqual(['call:key-mozart']);
			await page.getByRole('button', { name: askLeonardoToLeave }).click();
			expect(await reportsOf(page)).toEqual(['call:key-mozart', 'leave:key-leonardo']);
			await expect(page.getByRole('dialog')).toHaveCount(0);
			expect(page.url()).toBe(`${origin}/?agents=`);
		});

		test('gives the waiting row no button and keeps the dots still under reduced motion', async ({ page }) => {
			await open(page);
			const waiting = page.getByRole('status');
			await expect(waiting).toHaveText(words['agent.calling']);
			await expect(waiting.getByRole('button')).toHaveCount(0);
			const dot = waiting.locator('i').first();
			await page.emulateMedia({ reducedMotion: 'no-preference' });
			await expect(dot).not.toHaveCSS('animation-name', 'none');
			await page.emulateMedia({ reducedMotion: 'reduce' });
			await expect(dot).toHaveCSS('animation-name', 'none');
		});

		const outcomes = [
			['ended-no-answer', 'agent.noAnswer'],
			['ended-busy', 'agent.busy'],
			['ended-owner-absent', 'agent.ownerAbsent'],
			['ended-not-everyone-agreed', 'agent.notEveryoneAgreed']
		] as const;

		for (const colorScheme of colorSchemes) {
			for (const width of widths) {
				for (const [variant, key] of outcomes) {
					test(`paints the ${variant} row muted with a small icon and no key in ${colorScheme} at ${width} px`, async ({
						page
					}) => {
						await page.emulateMedia({ colorScheme });
						await page.setViewportSize({ width, height: 800 });
						await openWithClockPaused(page, variant);
						const row = page.getByRole('listitem').first();
						const outcome = row.getByRole('status');
						await expect(outcome).toHaveText(words[key]);
						await expect(row.getByRole('button')).toHaveCount(0);
						const tokens = await resolveStyle(page, { color: 'var(--text-muted)' }, ['color']);
						await expect(outcome).toHaveCSS('color', tokens.color);
						const icon = outcome.locator('svg');
						expect(await numberOf(icon, 'width')).toBe(await numberOf(icon, 'height'));
						expect(await numberOf(icon, 'height')).toBeLessThanOrEqual(await numberOf(outcome, 'height'));
						await expect(outcome.locator('i')).toHaveCount(0);
						const box = (await outcome.boundingBox())!;
						expect(box.x + box.width).toBeLessThanOrEqual(width);
						expect(
							await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)
						).toBe(true);
					});
				}
			}
		}

		test('keeps an outcome inside a narrow panel, its text beside the icon', async ({
			page
		}) => {
			await openWithClockPaused(page, 'ended-not-everyone-agreed');
			const list = page.getByRole('list');
			await list.evaluate((node) => {
				node.closest('div')!.style.width = '280px';
			});
			const outcome = page.getByRole('listitem').first().getByRole('status');
			await expect(outcome).toHaveText(words['agent.notEveryoneAgreed']);
			const panel = (await list.boundingBox())!;
			const icon = (await outcome.locator('svg').boundingBox())!;
			const lines = await outcome.evaluate((node) => {
				const range = document.createRange();
				range.selectNodeContents([...node.childNodes].find((child) => child.textContent?.trim())!);
				return [...range.getClientRects()].map(({ left, right }) => ({ left, right }));
			});
			const box = (await outcome.boundingBox())!;
			expect(box.x + box.width).toBeLessThanOrEqual(panel.x + panel.width);
			expect(icon.x).toBeGreaterThanOrEqual(panel.x);
			for (const line of lines) {
				expect(line.left).toBeGreaterThanOrEqual(icon.x + icon.width);
				expect(line.right).toBeLessThanOrEqual(panel.x + panel.width);
			}
		});

		test(`draws the source language words of an outcome`, async ({ page }) => {
			await openWithClockPaused(page, 'ended-no-answer');
			await expect(page.getByRole('listitem').first().getByRole('status')).toHaveText(
				words['agent.noAnswer']
			);
		});

		test('shows the outcome still under reduced motion, clears it, draws the row callable again and reports the call', async ({
			page
		}) => {
			await page.emulateMedia({ reducedMotion: 'reduce' });
			await openWithClockPaused(page, 'ended-busy');
			const outcome = page.getByRole('status').filter({ hasText: words['agent.busy'] });
			await expect(outcome).toBeVisible();
			const boxBefore = await outcome.boundingBox();
			expect(await page.evaluate(() => document.getAnimations().length)).toBe(0);
			await expect(outcome.locator('i')).toHaveCount(0);
			expect(await outcome.boundingBox()).toEqual(boxBefore);
			const call = page.getByRole('button', { name: callMozart });
			await page.clock.runFor(outcomeMilliseconds);
			await expect(call).toBeVisible();
			await expect(page.getByRole('status').filter({ hasText: words['agent.busy'] })).toHaveCount(0);
			await call.click();
			expect(await reportsOf(page)).toEqual(['call:key-mozart']);
		});

		test('draws the empty sentence in place of the only row once an outcome that cannot be called again has shown, and shows it once more after a reload', async ({
			page
		}) => {
			await openWithClockPaused(page, 'ended-spent');
			await expect(page.getByRole('status').filter({ hasText: words['agent.busy'] })).toBeVisible();
			await page.clock.runFor(outcomeMilliseconds);
			await expect(page.getByRole('listitem')).toHaveCount(0);
			await expect(page.getByText(words['agent.empty'])).toBeVisible();
			await page.reload();
			await expect(page.getByRole('status').filter({ hasText: words['agent.busy'] })).toBeVisible();
		});

		test('does not show a shown outcome again for a row the app lists again after a gap', async ({
			page
		}) => {
			await openWithClockPaused(page, 'ended-gap');
			const outcome = page.getByRole('status').filter({ hasText: words['agent.busy'] });
			const drop = page.getByRole('button', { name: 'Drop the list' });
			const list = page.getByRole('button', { name: 'List the ended row' });
			await expect(outcome).toBeVisible();
			await page.clock.runFor(outcomeMilliseconds);
			await expect(page.getByRole('button', { name: callMozart })).toBeVisible();
			await drop.click();
			await expect(page.getByRole('listitem')).toHaveCount(0);
			await list.click();
			await expect(page.getByRole('button', { name: callMozart })).toBeVisible();
			await expect(outcome).toHaveCount(0);
		});

		test('shows the outcome of a row that left before it ran out in full from its return', async ({ page }) => {
			await openWithClockPaused(page, 'ended-gap');
			const outcome = page.getByRole('status').filter({ hasText: words['agent.busy'] });
			await expect(outcome).toBeVisible();
			await page.clock.runFor(outcomeMilliseconds - 1000);
			await page.getByRole('button', { name: 'Drop the list' }).click();
			await expect(page.getByRole('listitem')).toHaveCount(0);
			await page.getByRole('button', { name: 'List the ended row' }).click();
			await expect(outcome).toBeVisible();
			await page.clock.runFor(outcomeMilliseconds - 1);
			await expect(outcome).toBeVisible();
			await page.clock.runFor(1);
			await expect(page.getByRole('button', { name: callMozart })).toBeVisible();
			await expect(outcome).toHaveCount(0);
		});

		test('is operable by keyboard in reading order', async ({ page }) => {
			await open(page);
			await page.keyboard.press('Tab');
			await expect(page.getByRole('button', { name: callMozart })).toBeFocused();
			await page.keyboard.press('Tab');
			await expect(page.getByRole('button', { name: askLeonardoToLeave })).toBeFocused();
			await page.keyboard.press('Enter');
			expect(await reportsOf(page)).toEqual(['leave:key-leonardo']);
		});

		for (const width of widths) {
			test(`draws the source language words in every row, the refusal and the empty sentence at ${width} px`, async ({
				page
			}) => {
				await page.setViewportSize({ width, height: 800 });
				await open(page, 'refusal');
				await expect(page.locator('html')).toHaveAttribute('lang', sourceLanguage);
				await expect(page.getByRole('alert')).toHaveText(words['agent.ownerAbsent']);
				await expect(page.getByRole('status')).toHaveText(words['agent.calling']);
				for (const name of [
					words['agent.callLabel']({ name: mozart }),
					words['agent.askToLeaveLabel']({ name: leonardo })
				]) {
					const box = (await page.getByRole('button', { name }).boundingBox())!;
					expect(box.x).toBeGreaterThanOrEqual(0);
					expect(box.x + box.width).toBeLessThanOrEqual(width);
				}
				expect(
					await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)
				).toBe(true);
				await route(page.context());
				await page.goto(`${origin}/?agents=empty`);
				await expect(page.getByText(words['agent.empty'])).toBeVisible();
			});
		}

		test('draws only the empty sentence when no agent is listed', async ({ page }) => {
			await route(page.context());
			await page.goto(`${origin}/?agents=empty`);
			await expect(page.getByText(words['agent.empty'])).toBeVisible();
			await expect(page.getByRole('button')).toHaveCount(0);
			await expect(page.getByRole('list')).toHaveCount(0);
		});

		test('draws the place-full sentence in place of the empty sentence when the place is full', async ({ page }) => {
			await route(page.context());
			await page.goto(`${origin}/?agents=empty-full`);
			await expect(page.getByText(words['agent.placeFull'])).toBeVisible();
			await expect(page.getByText(words['agent.empty'])).toHaveCount(0);
			await expect(page.getByRole('button')).toHaveCount(0);
			await expect(page.getByRole('list')).toHaveCount(0);
		});

		for (const colorScheme of colorSchemes) {
			for (const width of widths) {
				test(`draws the place-full sentence once, muted, below the rows in ${colorScheme} at ${width} px`, async ({
					page
				}) => {
					await page.emulateMedia({ colorScheme });
					await page.setViewportSize({ width, height: 800 });
					await open(page, 'full');
					const tokens = await resolveStyle(page, { color: 'var(--text-muted)' }, ['color']);
					const sentence = page.getByText(words['agent.placeFull']);
					await expect(sentence).toHaveCount(1);
					await expect(sentence).toHaveCSS('color', tokens.color);
					await expect(page.getByRole('alert')).toHaveCount(0);
					const list = await page.getByRole('list').boundingBox();
					const line = await sentence.boundingBox();
					expect(line!.y).toBeGreaterThanOrEqual(list!.y + list!.height);
				});

				test(`draws only the place-full refusal, once, in ${colorScheme} at ${width} px`, async ({
					page
				}) => {
					await page.emulateMedia({ colorScheme });
					await page.setViewportSize({ width, height: 800 });
					await open(page, 'full-place-full');
					await expect(page.getByRole('alert')).toHaveText(words['agent.placeFull']);
					await expect(page.getByText(words['agent.placeFull'])).toHaveCount(1);
					await expect(page.getByRole('list')).toHaveCount(1);
				});
			}
		}

		for (const [variant, key] of [
			['empty-refusal', 'agent.ownerAbsent'],
			['empty-place-full', 'agent.placeFull']
		] as const) {
			test(`draws only the ${variant} refusal, once, when no agent is listed`, async ({ page }) => {
				await route(page.context());
				await page.goto(`${origin}/?agents=${variant}`);
				await expect(page.getByRole('alert')).toHaveText(words[key]);
				await expect(page.getByText(words[key])).toHaveCount(1);
				await expect(page.getByText(words['agent.empty'])).toHaveCount(0);
				await expect(page.getByRole('button')).toHaveCount(0);
				await expect(page.getByRole('list')).toHaveCount(0);
			});
		}
	});
}
