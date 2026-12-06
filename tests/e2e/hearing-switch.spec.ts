import { expect, test } from './coverage.ts';
import type { Locator, Page } from '@playwright/test';
import type { KitLanguage, KitWords } from 'overnightworks-design';
import { colorSchemes, consumerNames, consumerTitle, languages, useConsumer, widths } from './build-consumer.ts';
import { notHearingReasonOf } from './not-hearing-reason.ts';
import { reportsOf, resolveStyle, touchTargetFloor } from './probe.ts';

const nameKeys = {
	hear: 'hearing.hearSwitchName',
	listen: 'hearing.listenSwitchName',
	see: 'hearing.seeSwitchName'
} as const satisfies Record<'hear' | 'listen' | 'see', keyof KitWords>;

/** The computed `transform` of the knob, the track's `::after`. */
const knobTransform = (track: Locator) => track.evaluate((node) => getComputedStyle(node, '::after').transform);

for (const consumer of consumerNames) {
	test.describe(consumerTitle('the hearing switch', consumer), () => {
		const { en, wordsOf, open: openAt } = useConsumer(consumer);

		const chipOf = (page: Page, kind: 'hear' | 'listen' | 'see', language: KitLanguage = 'en') =>
			page.getByRole('switch', { name: wordsOf[language][nameKeys[kind]]({ agent: 'Mozart' }), exact: true });

		async function open(page: Page, variant = '', language: KitLanguage = 'en'): Promise<void> {
			await openAt(page, `hearing=${variant}`, language);
			await expect(page.getByRole('switch').first()).toBeVisible();
		}

		test('blurs the video behind the chip, so the built CSS keeps the standard backdrop-filter', async ({ page }) => {
			await open(page);
			await expect(chipOf(page, 'hear')).not.toHaveCSS('backdrop-filter', 'none');
		});

		for (const colorScheme of colorSchemes) {
			test(`puts the chip on the stage glass, its off label softened and its knob in the on-stage ink in ${colorScheme}`, async ({
				page
			}) => {
				await page.emulateMedia({ colorScheme, reducedMotion: 'reduce' });
				await open(page, 'off');
				const tokens = await resolveStyle(
					page,
					{ 'background-color': 'var(--glass-dark)', color: 'var(--on-stage-soft)', 'border-top-color': 'var(--on-stage)' },
					['background-color', 'color', 'border-top-color']
				);
				const chip = chipOf(page, 'hear');
				await expect(chip).toHaveAttribute('aria-checked', 'false');
				await expect(chip).toHaveCSS('background-color', tokens['background-color']);
				await expect(chip.locator('span').nth(1)).toHaveCSS('color', tokens.color);
				const knob = await chip.locator('span[aria-hidden]').evaluate((node) => getComputedStyle(node, '::after').backgroundColor);
				expect(knob).toBe(tokens['border-top-color']);
			});
		}

		for (const kind of ['hear', 'see'] as const) {
			for (const colorScheme of colorSchemes) {
				for (const width of widths) {
					test(`paints an on ${kind} chip in the app accent and an off chip softened, on its own glass, in ${colorScheme} at ${width} px`, async ({
						page
					}) => {
						await page.emulateMedia({ colorScheme, reducedMotion: 'reduce' });
						await page.setViewportSize({ width, height: 800 });
						await open(page, 'see');
						const tokens = await resolveStyle(
							page,
							{ color: 'var(--accent)', 'background-color': 'var(--surface)', 'border-top-color': 'var(--text)' },
							['color', 'background-color', 'border-top-color']
						);

						const on = chipOf(page, kind);
						await expect(on).toHaveAttribute('aria-checked', 'true');
						await expect(on.locator('svg')).toHaveCSS('color', tokens.color);
						await expect(on.locator('span[aria-hidden]')).toHaveCSS('background-color', tokens.color);
						const onInk = await on.evaluate((node) => getComputedStyle(node.querySelector('span:nth-child(2)')!).color);
						const onKnob = await knobTransform(on.locator('span[aria-hidden]'));
						expect(onKnob).not.toBe('none');
						await expect(on).not.toHaveCSS('background-color', tokens['background-color']);
						await expect(on).not.toHaveCSS('color', tokens['border-top-color']);

						await open(page, 'see,off');
						const off = chipOf(page, kind);
						await expect(off).toHaveAttribute('aria-checked', 'false');
						await expect(off.locator('svg')).not.toHaveCSS('color', tokens.color);
						await expect(off.locator('span[aria-hidden]')).not.toHaveCSS('background-color', tokens.color);
						expect(await knobTransform(off.locator('span[aria-hidden]'))).not.toBe(onKnob);
						await expect(off.locator('span').nth(1)).not.toHaveCSS('color', onInk);
					});
				}
			}
		}

		for (const width of widths) {
			test(`keeps every chip inside the viewport in the de words at ${width} px`, async ({ page }) => {
				await page.setViewportSize({ width, height: 800 });
				await open(page, 'see', 'de');
				for (const kind of ['hear', 'listen', 'see'] as const) {
					const box = (await chipOf(page, kind, 'de').boundingBox())!;
					expect(box.x).toBeGreaterThanOrEqual(0);
					expect(box.x + box.width).toBeLessThanOrEqual(width);
				}
				expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
			});
		}

		for (const language of languages) {
			test(`names each chip by its ${language} label and lang`, async ({ page }) => {
				await open(page, '', language);
				await expect(page.locator('html')).toHaveAttribute('lang', language);
				await expect(chipOf(page, 'listen', language)).toHaveText(wordsOf[language]['hearing.iWantToHearAgent']);
				await expect(page.getByRole('switch')).toHaveCount(2);
			});
		}

		for (const language of languages) {
			test(`shows the see chip by its short ${language} word and names it by the full words`, async ({ page }) => {
				await open(page, 'see', language);
				await expect(chipOf(page, 'see', language)).toHaveText(wordsOf[language]['hearing.seeShort']);
				await expect(page.getByRole('switch')).toHaveCount(3);
			});
		}

		for (const colorScheme of colorSchemes) {
			for (const width of widths) {
				for (const language of languages) {
					test(`keeps the compact see chip whole, pressable and inside a 120 px container beside the hearing chip in ${language}, ${colorScheme} at ${width} px`, async ({
						page
					}) => {
						await page.emulateMedia({ colorScheme, reducedMotion: 'reduce' });
						await page.setViewportSize({ width, height: 800 });
						await open(page, 'narrow', language);
						const see = chipOf(page, 'see', language);
						const stage = (await page.locator('.hearing-stage').boundingBox())!;
						const track = see.locator('span[aria-hidden]');
						for (const on of [true, false]) {
							await expect(see).toHaveAttribute('aria-checked', String(on));
							const box = (await see.boundingBox())!;
							const trackBox = (await track.boundingBox())!;
							const iconBox = (await see.locator('svg').boundingBox())!;
							expect(box.x).toBeGreaterThanOrEqual(stage.x);
							expect(box.x + box.width).toBeLessThanOrEqual(stage.x + stage.width);
							expect(iconBox.x).toBeGreaterThanOrEqual(trackBox.x);
							expect(iconBox.x + iconBox.width).toBeLessThanOrEqual(trackBox.x + trackBox.width);
							expect(iconBox.y).toBeGreaterThanOrEqual(trackBox.y);
							expect(iconBox.y + iconBox.height).toBeLessThanOrEqual(trackBox.y + trackBox.height);
							const label = (await see.locator('span').nth(1).boundingBox())!;
							expect(label.width).toBeLessThanOrEqual(1);
							await see.click();
							await expect(see).toHaveAttribute('aria-checked', String(!on));
						}
						expect(await reportsOf(page)).toEqual(['see:false', 'see:true']);
						const hear = (await chipOf(page, 'hear', language).boundingBox())!;
						expect(hear.x + hear.width).toBeLessThanOrEqual(stage.x + stage.width);
						expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
					});
				}
			}
		}

		test('moves the icon with the knob on a compact chip', async ({ page }) => {
			await page.emulateMedia({ reducedMotion: 'reduce' });
			await open(page, 'narrow');
			const see = chipOf(page, 'see');
			const iconX = async () => (await see.locator('svg').boundingBox())!.x;
			const on = await iconX();
			await see.click();
			expect(await iconX()).toBeLessThan(on);
		});

		test.describe('with a finger at 390 px', () => {
			test.use({ hasTouch: true, isMobile: true, viewport: { width: 390, height: 800 } });

			const reach = 20;
			const directions = [[0, -1], [0, 1], [-1, 0], [1, 0]] as const;
			const kinds = ['hear', 'listen', 'see'] as const;

			async function tapsLandOnChip(page: Page, kind: (typeof kinds)[number]) {
				const chip = chipOf(page, kind);
				const box = (await chip.boundingBox())!;
				const layout = await chip.evaluate((node) => {
					const margin = getComputedStyle(node);
					return {
						width: node.getBoundingClientRect().width + parseFloat(margin.marginLeft) + parseFloat(margin.marginRight),
						height: node.getBoundingClientRect().height + parseFloat(margin.marginTop) + parseFloat(margin.marginBottom)
					};
				});
				expect(layout.width).toBeGreaterThanOrEqual(touchTargetFloor);
				expect(layout.height).toBeGreaterThanOrEqual(touchTargetFloor);
				for (const [dx, dy] of directions) {
					const point = { x: box.x + box.width / 2 + dx * reach, y: box.y + box.height / 2 + dy * reach };
					expect(
						await chip.evaluate((node, at) => node.contains(document.elementFromPoint(at.x, at.y)), point)
					).toBe(true);
					const before = await chip.getAttribute('aria-checked');
					const reported = (await reportsOf(page)).length;
					await page.touchscreen.tap(point.x, point.y);
					await expect(chip).toHaveAttribute('aria-checked', String(before !== 'true'));
					expect((await reportsOf(page)).slice(reported)).toEqual([`${kind}:${before !== 'true'}`]);
				}
			}

			const arrangements = [
				{ name: 'stacked full', flags: 'see', kinds },
				{ name: 'stacked compact', flags: 'see,compact', kinds },
				{ name: 'side by side full hear and see', flags: 'hear,see,row', kinds: ['hear', 'see'] as const },
				{ name: 'side by side full listen and see', flags: 'listen,see,row', kinds: ['listen', 'see'] as const },
				{ name: 'side by side compact', flags: 'see,compact,row', kinds }
			];
			for (const { name, flags, kinds: shown } of arrangements) {
				for (const order of ['in reading order', 'in reverse DOM order']) {
					test(`reaches every ${name} chip from ${reach} px off its centre in four directions, ${order}`, async ({ page }) => {
						await open(page, order === 'in reading order' ? flags : `${flags},reverse`);
						expect(await page.evaluate(() => matchMedia('(any-pointer: coarse)').matches)).toBe(true);
						for (const kind of shown) await tapsLandOnChip(page, kind);
					});
				}
			}

			test('keeps a compact chip beside the hearing chip reachable in the narrow container', async ({ page }) => {
				await open(page, 'narrow');
				await tapsLandOnChip(page, 'see');
			});

			test('draws the hearing chip beside a compact chip as wide as under a fine pointer', async ({ page, browser, driveCoverage }) => {
				await open(page, 'narrow');
				const drawn = async (target: Page) => (await chipOf(target, 'hear').boundingBox())!.width;
				const coarse = await drawn(page);
				const fineContext = await browser.newContext({ hasTouch: false, isMobile: false, viewport: { width: 390, height: 800 } });
				await driveCoverage.watch(fineContext);
				try {
					const fine = await fineContext.newPage();
					await open(fine, 'narrow');
					expect(await fine.evaluate(() => matchMedia('(any-pointer: coarse)').matches)).toBe(false);
					expect(coarse).toBeCloseTo(await drawn(fine), 0);
				} finally {
					await fineContext.close();
				}
			});
		});

		for (const language of languages) {
			test(`keeps the name of an on chip while not hearing and carries the reason as its description and title in ${language}`, async ({
				page
			}) => {
				await open(page, 'hear,notHearing', language);
				const chip = chipOf(page, 'hear', language);
				const description = wordsOf[language]['hearing.switchNotHearing']({ reason: notHearingReasonOf(language) });
				await expect(chip).toHaveAttribute('aria-checked', 'true');
				await expect(chip).toHaveAccessibleDescription(description);
				await expect(chip).toHaveAttribute('title', description);
				await expect(chip.locator('.label')).toHaveText(
					`${wordsOf[language]['hearing.agentMayHearMe']} ${notHearingReasonOf(language)}`
				);
			});
		}

		for (const colorScheme of colorSchemes) {
			test(`tells not hearing from hearing and from off by its struck ear and on knob, with no fail colour, in ${colorScheme}`, async ({
				page
			}) => {
				await page.emulateMedia({ colorScheme, reducedMotion: 'reduce' });
				await open(page, 'hear,notHearing');
				const tokens = await resolveStyle(page, { color: 'var(--fail)', 'border-top-color': 'var(--accent)' }, [
					'color',
					'border-top-color'
				]);
				const chip = chipOf(page, 'hear');
				const knobOn = await knobTransform(chip.locator('span[aria-hidden]'));
				await expect(chip.locator('svg path')).toHaveCount(3);
				await expect(chip.locator('span[aria-hidden]')).toHaveCSS('background-color', tokens['border-top-color']);
				for (const part of [chip, chip.locator('svg'), chip.locator('.label'), chip.locator('.reason')]) {
					await expect(part).not.toHaveCSS('color', tokens.color);
				}
				await expect(chip).not.toHaveCSS('background-color', tokens.color);

				await open(page, 'hear');
				await expect(chipOf(page, 'hear').locator('svg path')).toHaveCount(2);
				expect(await knobTransform(chipOf(page, 'hear').locator('span[aria-hidden]'))).toBe(knobOn);
				await open(page, 'hear,off');
				await expect(chipOf(page, 'hear').locator('svg path')).toHaveCount(3);
				expect(await knobTransform(chipOf(page, 'hear').locator('span[aria-hidden]'))).not.toBe(knobOn);
			});
		}

		test('shows no reason on a compact chip and keeps it described', async ({ page }) => {
			await open(page, 'hear,notHearing,compact');
			const chip = chipOf(page, 'hear');
			await expect(chip.locator('.reason')).toHaveCount(0);
			await expect(chip).toHaveAccessibleDescription(
				wordsOf.en['hearing.switchNotHearing']({ reason: notHearingReasonOf('en') })
			);
		});

		for (const width of widths) {
			test(`ends a reason that does not fit in an ellipsis inside the chip, never cutting its name or title, at ${width} px`, async ({
				page
			}) => {
				await page.setViewportSize({ width, height: 800 });
				await open(page, 'hear,notHearing,longReason');
				const chip = chipOf(page, 'hear');
				const label = chip.locator('.label');
				await expect(label).toHaveCSS('text-overflow', 'ellipsis');
				expect(await label.evaluate((node) => node.scrollWidth > node.clientWidth)).toBe(true);
				const stage = (await page.locator('.hearing-stage').boundingBox())!;
				const box = (await chip.boundingBox())!;
				expect(box.x + box.width).toBeLessThanOrEqual(stage.x + stage.width);
				expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
				await expect(chip).toHaveAttribute('title', wordsOf.en['hearing.switchNotHearing']({ reason: notHearingReasonOf('en', true) }));
				await expect(chip).toHaveAccessibleName(wordsOf.en['hearing.hearSwitchName']({ agent: 'Mozart' }));
			});
		}

		test('stays pressable while not hearing, and a press turns it off and drops the reason', async ({ page }) => {
			await open(page, 'hear,notHearing');
			const chip = chipOf(page, 'hear');
			await chip.click();
			expect(await reportsOf(page)).toEqual(['hear:false']);
			await expect(chip).toHaveAttribute('aria-checked', 'false');
			await expect(chip).not.toHaveAttribute('title');
			await expect(chip.locator('.reason')).toHaveCount(0);
		});

		test('reports the negated state of each chip and follows the app when it takes the change', async ({ page }) => {
			await open(page);
			await chipOf(page, 'hear').click();
			expect(await reportsOf(page)).toEqual(['hear:false']);
			await expect(chipOf(page, 'hear')).toHaveAttribute('aria-checked', 'false');
			await chipOf(page, 'hear').click();
			await chipOf(page, 'listen').click();
			expect(await reportsOf(page)).toEqual(['hear:false', 'hear:true', 'listen:false']);
			await expect(chipOf(page, 'hear')).toHaveAttribute('aria-checked', 'true');
			await expect(chipOf(page, 'listen')).toHaveAttribute('aria-checked', 'false');
		});

		test('never flips itself when the app ignores the change', async ({ page }) => {
			await open(page, 'ignore');
			await chipOf(page, 'hear').click();
			await chipOf(page, 'hear').click();
			expect(await reportsOf(page)).toEqual(['hear:false', 'hear:false']);
			await expect(chipOf(page, 'hear')).toHaveAttribute('aria-checked', 'true');
		});

		test('is operable by keyboard with Space and Enter, in reading order, with a visible focus ring', async ({ page }) => {
			await open(page);
			const accent = (await resolveStyle(page, { 'outline-color': 'var(--accent)' }, ['outline-color']))[
				'outline-color'
			];
			await page.keyboard.press('Tab');
			await expect(chipOf(page, 'hear')).toBeFocused();
			await expect(chipOf(page, 'hear')).toHaveCSS('outline-style', 'solid');
			await expect(chipOf(page, 'hear')).toHaveCSS('outline-color', accent);
			await page.keyboard.press('Space');
			await page.keyboard.press('Enter');
			expect(await reportsOf(page)).toEqual(['hear:false', 'hear:true']);
			await page.keyboard.press('Tab');
			await expect(chipOf(page, 'listen')).toBeFocused();
			await page.keyboard.press('Space');
			expect(await reportsOf(page)).toEqual(['hear:false', 'hear:true', 'listen:false']);
		});

		test('moves the knob with a transition only while motion is allowed', async ({ page }) => {
			await open(page);
			const track = chipOf(page, 'hear').locator('span[aria-hidden]');
			const duration = () => track.evaluate((node) => getComputedStyle(node, '::after').transitionDuration);
			await page.emulateMedia({ reducedMotion: 'no-preference' });
			expect(await duration()).not.toBe('0s');
			await page.emulateMedia({ reducedMotion: 'reduce' });
			expect(await duration()).toBe('0s');
		});

		test('shows the chip in the en words by its icon and label only', async ({ page }) => {
			await open(page);
			await expect(chipOf(page, 'hear')).toHaveText(en['hearing.agentMayHearMe']);
			await expect(chipOf(page, 'hear').locator('svg')).toHaveCount(1);
		});
	});
}
