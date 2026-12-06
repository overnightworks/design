import { existsSync } from 'node:fs';
import type { Frame, FrameLocator, Page } from '@playwright/test';
import { assertRenderPass, standardSizes } from 'overnightworks-design/testing';
import { expect, test } from './coverage.ts';
import { colorSchemes, languages, origin, routeTo } from './build-consumer.ts';
import { builtOnDemandSentence, checkoutVersion, frameAddress, partsPageDirectory, servePartsPage } from './parts-page.ts';
import { parts, variantsOf, type Variant } from './variants.ts';

type Language = (typeof languages)[number];
type Theme = (typeof colorSchemes)[number];

/** The language a state shows: a state that names its own words keeps them. */
const languageOf = (variant: Variant, language: Language): string => new URLSearchParams(variant.query).get('words') ?? language;

/** A frame shows the part its state belongs to, in its theme and language, with something rendered. */
async function expectFrameRenders(frame: FrameLocator, variant: Variant, theme: Theme, language: Language): Promise<void> {
	const html = frame.locator('html');
	await expect(html).toHaveAttribute('data-part', variant.part.id);
	await expect(html).toHaveAttribute('data-theme', theme);
	await expect(html).toHaveAttribute('lang', languageOf(variant, language));
	await expect(frame.locator('body > *').first()).toBeAttached();
}

/** The sign-in page clips its decorative glow by design. */
const allowOverflow = ['.signin'];

/** The row of three hearing chips is wider than a phone's frame, where a chip squeezes below its own content until the chips fit. */
const allowOverflowAtPhoneWidth = [...allowOverflow, '.hearing-stage-row'];

const overflowAllowedAt = (width: number): string[] => (width === standardSizes[0].width ? allowOverflowAtPhoneWidth : allowOverflow);

async function contentFrameAt(page: Page, address: string): Promise<Frame> {
	const frame = await page.locator(`iframe[src="${address}"]`).elementHandle().then((handle) => handle.contentFrame());
	if (!frame) throw new Error(`The frame ${address} has no document.`);
	return frame;
}

test.describe('the built parts page', () => {
	test.beforeAll(() => {
		// `pnpm run build:parts-page` builds the page from the tarball; this spec reads that output.
		expect(existsSync(partsPageDirectory), 'run pnpm run build:parts-page first').toBe(true);
	});
	test.beforeEach(({ page }) => routeTo(page.context(), partsPageDirectory));

	test('the front door opens the German index and keeps the English link on the language switch', async ({ page }) => {
		await page.goto(`${origin}/index.html`);
		await expect(page).toHaveURL(`${origin}/de/index.html`);
		await expect(page.locator('nav.switch a[aria-current="true"]')).toHaveText('Deutsch');
		await expect(page.locator('nav.switch a[href="../en/index.html"]')).toBeVisible();
	});

	test('the index says it was built on demand from this checkout and names no release shipping it', async ({ page }) => {
		await page.goto(`${origin}/de/index.html`);
		await expect(page.locator('header.top p')).toHaveText(builtOnDemandSentence(checkoutVersion()));
		await expect(page.locator('header.top h1')).toContainText(checkoutVersion());
	});

	for (const language of languages) {
		test(`the index in ${language} links every part and shows its first state in light and dark`, async ({ page }) => {
			await page.goto(`${origin}/${language}/index.html`);
			for (const part of parts) {
				await expect(page.locator(`a.part[href="${part.id}.html"]`)).toContainText(part.name);
				for (const theme of colorSchemes) {
					const address = frameAddress(variantsOf(part)[0], theme, language);
					await expectFrameRenders(
						page.frameLocator(`a.part[href="${part.id}.html"] iframe[src="${address}"]`),
						variantsOf(part)[0],
						theme,
						language
					);
				}
			}
		});

		for (const part of parts) {
			test(`the ${part.name} page in ${language} shows each of its states in light and dark`, async ({ page }) => {
				await page.goto(`${origin}/${language}/${part.id}.html`);
				for (const variant of variantsOf(part)) {
					for (const theme of colorSchemes) {
						const address = frameAddress(variant, theme, language);
						await expectFrameRenders(page.frameLocator(`iframe[src="${address}"]`), variant, theme, language);
					}
				}
				await expect(page.locator('section.variant')).toHaveCount(variantsOf(part).length);
			});

			for (const size of standardSizes) {
				test(`the ${part.name} page in ${language} passes the render pass in each state and theme at ${size.width}px`, async ({ page }) => {
					await page.setViewportSize(size);
					await page.goto(`${origin}/${language}/${part.id}.html`);
					for (const variant of variantsOf(part)) {
						for (const theme of colorSchemes) {
							await test.step(`${variant.label}, ${theme}`, async () => {
								const address = frameAddress(variant, theme, language);
								await expectFrameRenders(page.frameLocator(`iframe[src="${address}"]`), variant, theme, language);
								await assertRenderPass(await contentFrameAt(page, address), { language: languageOf(variant, language), allowOverflow: overflowAllowedAt(size.width) });
							});
						}
					}
				});
			}
		}
	}
});

test('the served page answers on loopback only, with the index and a part page, and not for a missing page', async ({ request }) => {
	const server = await servePartsPage();
	try {
		expect(new URL(server.address).hostname).toBe('127.0.0.1');
		const [part] = parts;
		const index = await request.get(`${server.address}/de/index.html`);
		expect(await index.text()).toContain(`design ${checkoutVersion()}`);
		const partPage = await request.get(`${server.address}/en/${part.id}.html`);
		expect(await partPage.text()).toContain(`<h1>${part.name}</h1>`);
		expect((await request.get(`${server.address}/en/nonexistent.html`)).status()).toBe(404);
	} finally {
		await server.close();
	}
});
