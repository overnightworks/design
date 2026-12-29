import { expect, test } from './coverage.ts';
import type { Locator, Page } from '@playwright/test';
import { colorSchemes, consumerNames, consumerTitle, sourceLanguage, useConsumer } from './build-consumer.ts';
import { longWordReasonOf, notHearingReasonOf, secondLineReasonOf, threeLinesReasonOf } from './not-hearing-reason.ts';
import { resolveStyle } from './probe.ts';

const pillOf = (mark: Locator) => mark.locator('.pill');
const discOf = (mark: Locator) => mark.locator('span').first();
const earOf = (mark: Locator) => discOf(mark).locator('svg.ear');
const eyeOf = (mark: Locator) => discOf(mark).locator('svg.eye');

async function expectBelowName(mark: Locator): Promise<void> {
	const pill = (await pillOf(mark).boundingBox())!;
	const name = (await mark.locator('.line').first().boundingBox())!;
	const reason = (await mark.locator('.reason').boundingBox())!;
	expect(reason.y).toBeGreaterThanOrEqual(name.y + name.height);
	expect(reason.y + reason.height).toBeLessThanOrEqual(pill.y + pill.height);
	expect(reason.x).toBeGreaterThanOrEqual(pill.x);
	expect(reason.x + reason.width).toBeLessThanOrEqual(pill.x + pill.width);
}

async function expectWholeReason(page: Page, mark: Locator): Promise<void> {
	const reason = mark.locator('.reason');
	await expect(reason).toHaveCSS('text-overflow', 'clip');
	expect(await reason.evaluate((node) => node.scrollWidth === node.clientWidth)).toBe(true);
	expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
}

async function expectLevel(first: Locator, second: Locator): Promise<void> {
	const one = (await first.boundingBox())!;
	const other = (await second.boundingBox())!;
	expect(Math.abs(one.y + one.height / 2 - (other.y + other.height / 2))).toBeLessThanOrEqual(1);
}

/** The agent's name in a pill with a reason, which holds name and reason each as a line of its own. */
const nameLineOf = (mark: Locator) => mark.locator('.line').first();

async function expectInsideColumn(page: Page, mark: Locator): Promise<void> {
	const stage = (await page.locator('.ear-stage').boundingBox())!;
	const box = (await mark.boundingBox())!;
	expect(box.x + box.width).toBeLessThanOrEqual(stage.x + stage.width);
	expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
}

for (const consumer of consumerNames) {
	test.describe(consumerTitle('the ear mark', consumer), () => {
		const { words, open: openAt } = useConsumer(consumer);

		async function open(page: Page, variant: string): Promise<void> {
			await openAt(page, `ear=${variant}`);
			await expect(page.getByRole('img').first()).toBeVisible();
		}

		test('blurs the video behind the disc and the pill, so the built CSS keeps the standard backdrop-filter', async ({
			page
		}) => {
			await open(page, 'one');
			const mark = page.getByRole('img');
			await expect(discOf(mark)).not.toHaveCSS('backdrop-filter', 'none');
			await expect(pillOf(mark)).not.toHaveCSS('backdrop-filter', 'none');
		});

		for (const colorScheme of colorSchemes) {
			test(`puts the disc and the pill on the stage glass and the name in the on-stage ink in ${colorScheme}`, async ({
				page
			}) => {
				await page.emulateMedia({ colorScheme });
				await open(page, 'one');
				const tokens = await resolveStyle(page, { 'background-color': 'var(--glass-dark)', color: 'var(--on-stage)' }, [
					'background-color',
					'color'
				]);
				const mark = page.getByRole('img');
				await expect(discOf(mark)).toHaveCSS('background-color', tokens['background-color']);
				await expect(pillOf(mark)).toHaveCSS('background-color', tokens['background-color']);
				await expect(pillOf(mark)).toHaveCSS('color', tokens.color);
			});
		}

		for (const colorScheme of colorSchemes) {
			test(`draws a round disc ringed in the app accent with the name pill beside it, in ${colorScheme}`, async ({
				page
			}) => {
				await page.emulateMedia({ colorScheme });
				await open(page, 'one');
				const tokens = await resolveStyle(page, { color: 'var(--accent)' }, ['color']);
				const mark = page.getByRole('img');
				const disc = discOf(mark);
				const pill = pillOf(mark);

				await expect(disc).toHaveCSS('color', tokens.color);
				expect(await disc.evaluate((node) => getComputedStyle(node).boxShadow)).toContain(tokens.color);
				await expect(disc).toHaveCSS('border-radius', '50%');
				const discBox = (await disc.boundingBox())!;
				expect(discBox.width).toBe(discBox.height);

				await expect(pill).toHaveText('Mozart');
				await expect(pill).not.toHaveCSS('color', tokens.color);
				const discGlass = await disc.evaluate((node) => getComputedStyle(node).backgroundColor);
				await expect(pill).toHaveCSS('background-color', discGlass);
				const pillBox = (await pill.boundingBox())!;
				expect(pillBox.x).toBeGreaterThanOrEqual(discBox.x + discBox.width);
				expect(Math.abs(pillBox.y + pillBox.height / 2 - (discBox.y + discBox.height / 2))).toBeLessThanOrEqual(1);
			});
		}

		test(`names the mark on one's own tile and on another person's tile`, async ({ page }) => {
			await open(page, 'one');
			await expect(page.locator('html')).toHaveAttribute('lang', sourceLanguage);
			const own = words['hearing.agentHearsYou']({ agent: 'Mozart' });
			await expect(page.getByRole('img', { name: own, exact: true })).toHaveAttribute('title', own);

			await open(page, 'two');
			const other = words['hearing.agentHearsPerson']({ agent: 'Mozart', name: 'Anna' });
			await expect(page.getByRole('img', { name: other, exact: true })).toHaveAttribute('title', other);
		});

		test(`stacks the marks of two agents in one column without overlap`, async ({ page }) => {
			await open(page, 'two');
			const first = page.getByRole('img', { name: /Mozart/ });
			const second = page.getByRole('img', { name: /Bach/ });
			const firstBox = (await first.boundingBox())!;
			const secondBox = (await second.boundingBox())!;
			expect(secondBox.x).toBe(firstBox.x);
			expect(secondBox.y).toBeGreaterThanOrEqual(firstBox.y + firstBox.height);
			await expect(discOf(first)).toBeVisible();
			await expect(discOf(second)).toBeVisible();
		});

		test(`ends a long agent name in an ellipsis inside its column`, async ({ page }) => {
			await open(page, 'long');
			const mark = page.getByRole('img');
			const pill = pillOf(mark);
			await expect(pill).toHaveCSS('text-overflow', 'ellipsis');
			expect(await pill.evaluate((node) => node.scrollWidth > node.clientWidth)).toBe(true);
			await expectInsideColumn(page, mark);
		});

		test(`ends a name that does not fit in an ellipsis on line one, with the reason below it and name and title whole`, async ({
			page
		}) => {
			await open(page, 'long,notHearing');
			const mark = page.getByRole('img');
			const name = mark.locator('.line').first();
			await expect(name).toHaveCSS('text-overflow', 'ellipsis');
			expect(await name.evaluate((node) => node.scrollWidth > node.clientWidth)).toBe(true);
			await expectBelowName(mark);
			await expectInsideColumn(page, mark);
			const full = words['hearing.agentNotHearingYou']({
				agent: 'Leonardo da Vinci, the long-named painter and inventor',
				reason: notHearingReasonOf(sourceLanguage)
			});
			await expect(mark).toHaveAttribute('title', full);
			await expect(mark).toHaveAccessibleName(full);
		});
		test(`names and titles a not hearing mark with its reason on one's own tile and on another person's`, async ({ page }) => {
			const reason = notHearingReasonOf(sourceLanguage);
			await open(page, 'one,notHearing');
			const own = words['hearing.agentNotHearingYou']({ agent: 'Mozart', reason });
			await expect(page.getByRole('img', { name: own, exact: true })).toHaveAttribute('title', own);

			await open(page, 'two,notHearing');
			const other = words['hearing.agentNotHearingPerson']({ agent: 'Mozart', name: 'Anna', reason });
			await expect(page.getByRole('img', { name: other, exact: true })).toHaveAttribute('title', other);
			await expect(page.getByRole('img', { name: words['hearing.agentHearsPerson']({ agent: 'Bach', name: 'Anna' }), exact: true })).toBeVisible();
		});

		for (const colorScheme of colorSchemes) {
			test(`takes the accent ring off the disc and strikes the ear through, with no fail colour, while not hearing in ${colorScheme}`, async ({
				page
			}) => {
				await page.emulateMedia({ colorScheme });
				await open(page, 'one,notHearing');
				const tokens = await resolveStyle(page, { color: 'var(--accent)', 'border-top-color': 'var(--fail)' }, [
					'color',
					'border-top-color'
				]);
				const mark = page.getByRole('img');
				const disc = discOf(mark);
				await expect(disc).toHaveCSS('box-shadow', 'none');
				await expect(disc).not.toHaveCSS('color', tokens.color);
				await expect(disc).not.toHaveCSS('color', tokens['border-top-color']);
				await expect(pillOf(mark)).not.toHaveCSS('color', tokens['border-top-color']);
				await expect(disc.locator('svg path')).toHaveCount(3);

				await open(page, 'one');
				await expect(discOf(page.getByRole('img')).locator('svg path')).toHaveCount(2);
			});
		}

		test('shows the reason after the agent name in the pill', async ({ page }) => {
			await open(page, 'one,notHearing');
			await expect(pillOf(page.getByRole('img'))).toHaveText(`Mozart ${notHearingReasonOf(sourceLanguage)}`);
		});

		const wrappedReasons = [
			{
				behaviour: 'wraps a reason wider than its own line over as many lines as it needs, with no clipping and no sideways scroll, never cutting the name or title',
				variant: 'one,notHearing,longReason',
				async expectMore(mark: Locator): Promise<void> {
					const full = words['hearing.agentNotHearingYou']({ agent: 'Mozart', reason: notHearingReasonOf(sourceLanguage, true) });
					await expect(mark).toHaveAttribute('title', full);
					await expect(mark).toHaveAccessibleName(full);
				}
			},
			{
				behaviour: 'shows a reason that needs three lines whole, with the disc level with the first line',
				variant: 'one,notHearing,threeLines',
				async expectMore(mark: Locator): Promise<void> {
					await expect(mark.locator('.reason')).toHaveText(threeLinesReasonOf(sourceLanguage));
					const reason = (await mark.locator('.reason').boundingBox())!;
					expect(reason.height).toBeGreaterThanOrEqual(3 * 22);
				}
			},
			{
				behaviour: 'puts a reason that fits its own line below the name, unclipped',
				variant: 'one,notHearing,twoLines',
				async expectMore(mark: Locator): Promise<void> {
					await expect(mark.locator('.reason')).toHaveText(secondLineReasonOf(sourceLanguage));
					expect(await mark.locator('.line').first().evaluate((node) => node.scrollWidth <= node.clientWidth)).toBe(true);
				}
			},
			{
				behaviour: 'breaks a reason word wider than the tile inside the word, whole and inside the column',
				variant: 'one,notHearing,longWord',
				async expectMore(mark: Locator): Promise<void> {
					const reason = mark.locator('.reason');
					await expect(reason).toHaveText(longWordReasonOf(sourceLanguage));
					const lines = await reason.evaluate((node) => {
						const range = document.createRange();
						range.selectNodeContents(node);
						return new Set(Array.from(range.getClientRects(), (rect) => Math.round(rect.top))).size;
					});
					expect(lines).toBeGreaterThanOrEqual(2);
				}
			}
		];

		for (const { behaviour, variant, expectMore } of wrappedReasons) {
			test(`${behaviour}`, async ({ page }) => {
				await open(page, variant);
				const mark = page.getByRole('img');
				await expectMore(mark);
				await expectWholeReason(page, mark);
				await expectBelowName(mark);
				await expectLevel(nameLineOf(mark), discOf(mark));
				await expectInsideColumn(page, mark);
			});
		}

		test(`keeps a short reason on one line beside the name`, async ({ page }) => {
			await open(page, 'one,notHearing,shortReason');
			const mark = page.getByRole('img');
			const name = (await mark.locator('.line').first().boundingBox())!;
			const reason = (await mark.locator('.reason').boundingBox())!;
			expect(reason.y).toBe(name.y);
			expect(reason.x).toBeGreaterThanOrEqual(name.x + name.width);
			await expectInsideColumn(page, mark);
		});

		test(`stacks a two line mark and a hearing mark in one column without overlap, discs at 30 px`, async ({
			page
		}) => {
			await open(page, 'two,notHearing,twoLines');
			const first = page.getByRole('img', { name: /Mozart/ });
			const second = page.getByRole('img', { name: /Bach/ });
			const firstBox = (await first.boundingBox())!;
			const secondBox = (await second.boundingBox())!;
			expect(secondBox.y).toBeGreaterThanOrEqual(firstBox.y + firstBox.height);
			const firstDisc = (await discOf(first).boundingBox())!;
			const secondDisc = (await discOf(second).boundingBox())!;
			expect([firstDisc.width, firstDisc.height, secondDisc.width, secondDisc.height]).toEqual([30, 30, 30, 30]);
			expect(secondDisc.x).toBe(firstDisc.x);
		});

		const compactShapes = [
			{ scenario: 'one', shape: '30 px disc', height: 30 },
			{ scenario: 'two', shape: '30 px disc', height: 30 },
			{ scenario: 'one,notHearing', shape: '30 px disc', height: 30 },
			{ scenario: 'one,see', shape: '30 px disc', height: 30 },
			{ scenario: 'one,hearAndSee', shape: '52 px capsule', height: 52 },
			{ scenario: 'one,hearAndSee,notHearing', shape: '52 px capsule', height: 52 }
		];

		for (const { scenario, shape, height } of compactShapes) {
			test(`draws only the ${shape} in the place of the full mark when compact, with the same role, name and title (${scenario})`, async ({
				page
			}) => {
				await open(page, scenario);
				const full = page.getByRole('img').first();
				const name = await full.getAttribute('aria-label');
				const title = await full.getAttribute('title');
				const fullBox = (await full.boundingBox())!;

				await open(page, `${scenario},compact`);
				const compact = page.getByRole('img').first();
				await expect(compact).toHaveAttribute('aria-label', name!);
				await expect(compact).toHaveAttribute('title', title!);
				await expect(compact).toHaveText('');
				const box = (await compact.boundingBox())!;
				expect(box.width).toBe(30);
				expect(box.height).toBe(height);
				expect(box.x).toBe(fullBox.x);
				expect(box.y).toBe(fullBox.y);
			});
		}

		test('aligns the compact discs of two agents at 30 px in one column', async ({ page }) => {
			await open(page, 'two,compact');
			const first = (await page.getByRole('img', { name: /Mozart/ }).boundingBox())!;
			const second = (await page.getByRole('img', { name: /Bach/ }).boundingBox())!;
			expect([first.width, second.width]).toEqual([30, 30]);
			expect(second.x).toBe(first.x);
		});

		test('draws only the eye in the round 30 px disc for an agent that may see and does not hear', async ({ page }) => {
			await open(page, 'one,see');
			const tokens = await resolveStyle(page, { color: 'var(--accent)' }, ['color']);
			const mark = page.getByRole('img');
			const disc = discOf(mark);
			await expect(eyeOf(mark)).toHaveCount(1);
			await expect(earOf(mark)).toHaveCount(0);
			await expect(disc).toHaveCSS('border-radius', '50%');
			await expect(disc).toHaveCSS('color', tokens.color);
			const box = (await disc.boundingBox())!;
			expect([box.width, box.height]).toEqual([30, 30]);
			await expectLevel(pillOf(mark), disc);
		});

		for (const colorScheme of colorSchemes) {
			test(`draws the ear above the eye in one upright capsule in the app accent, with the name centred on it, in ${colorScheme}`, async ({
				page
			}) => {
				await page.emulateMedia({ colorScheme });
				await open(page, 'one,hearAndSee');
				const tokens = await resolveStyle(page, { color: 'var(--accent)' }, ['color']);
				const mark = page.getByRole('img');
				const capsule = discOf(mark);

				const box = (await capsule.boundingBox())!;
				expect([box.width, box.height]).toEqual([30, 52]);
				expect(await capsule.evaluate((node) => getComputedStyle(node).boxShadow)).toContain(tokens.color);
				await expect(earOf(mark)).toHaveCSS('color', tokens.color);
				await expect(eyeOf(mark)).toHaveCSS('color', tokens.color);
				const ear = (await earOf(mark).boundingBox())!;
				const eye = (await eyeOf(mark).boundingBox())!;
				expect(ear.y).toBeGreaterThanOrEqual(box.y);
				expect(eye.y).toBeGreaterThanOrEqual(ear.y + ear.height);
				expect(eye.y + eye.height).toBeLessThanOrEqual(box.y + box.height);
				await expectLevel(pillOf(mark), capsule);
			});

			test(`strikes the ear through and softens it alone, keeping eye and ring in the app accent, for an agent that may see but does not hear, in ${colorScheme}`, async ({
				page
			}) => {
				await page.emulateMedia({ colorScheme });
				await open(page, 'one,hearAndSee,notHearing');
				const tokens = await resolveStyle(page, { color: 'var(--accent)', 'border-top-color': 'var(--on-stage-soft)' }, [
					'color',
					'border-top-color'
				]);
				const mark = page.getByRole('img');
				await expect(earOf(mark)).toHaveCSS('color', tokens['border-top-color']);
				await expect(earOf(mark).locator('path')).toHaveCount(3);
				await expect(eyeOf(mark)).toHaveCSS('color', tokens.color);
				await expect(eyeOf(mark).locator('path')).toHaveCount(2);
				expect(await discOf(mark).evaluate((node) => getComputedStyle(node).boxShadow)).toContain(tokens.color);
			});
		}

		for (const reason of ['shortReason', 'twoLines', 'threeLines']) {
			test(`keeps the name level with the ear at the top of the capsule while not hearing (${reason})`, async ({ page }) => {
				await open(page, `one,hearAndSee,notHearing,${reason}`);
				const mark = page.getByRole('img');
				await expectLevel(nameLineOf(mark), earOf(mark));
				const box = (await discOf(mark).boundingBox())!;
				expect([box.width, box.height]).toEqual([30, 52]);
				await expectInsideColumn(page, mark);
			});
		}

		test('stacks the capsules of two agents in one column without overlap', async ({ page }) => {
			await open(page, 'two,hearAndSee');
			const first = (await discOf(page.getByRole('img', { name: /Mozart/ })).boundingBox())!;
			const second = (await discOf(page.getByRole('img', { name: /Bach/ })).boundingBox())!;
			expect(second.x).toBe(first.x);
			expect(second.y).toBeGreaterThanOrEqual(first.y + first.height);
		});

		test('is never operable, hearing or not', async ({ page }) => {
			await open(page, 'one,notHearing');
			expect(await page.locator('button, a, [tabindex]').count()).toBe(0);
		});
	});
}
