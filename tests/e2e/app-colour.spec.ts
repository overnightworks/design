import { expect, test } from './coverage.ts';
import type { Page } from '@playwright/test';
import { colorSchemes, consumerNames, consumerTitle, origin, useConsumer } from './build-consumer.ts';
import { computedOf, resolveStyle } from './probe.ts';

/**
 * What an app sets of the three app colours, as CSS added to the consumer page, which sets all three. `spelledOut`
 * sets the ones it leaves out to their stand-ins, so both pages must render alike; a row that leaves none out has
 * no such page.
 */
const appColours = [
	{
		sets: 'no app colour',
		behaviour: 'shows --text and --bg as its stand-ins at rest and focused',
		css: ':root { --primary: initial; --accent: initial; --on-accent: initial; }',
		spelledOut: ':root { --primary: var(--text); --accent: var(--text); --on-accent: var(--bg); }',
		shown: { primary: 'var(--text)', accent: 'var(--text)', onAccent: 'var(--bg)' }
	},
	{
		sets: '--accent and --on-accent only',
		behaviour: 'shows --accent in place of --primary at rest and focused',
		css: ':root { --primary: initial; }',
		spelledOut: ':root { --primary: var(--accent); }',
		shown: { primary: 'var(--accent)', accent: 'var(--accent)', onAccent: 'var(--on-accent)' }
	},
	{
		sets: 'all three',
		behaviour: 'rings its kit controls in its own --accent',
		css: ':root {}',
		spelledOut: null,
		shown: { primary: 'var(--primary)', accent: 'var(--accent)', onAccent: 'var(--on-accent)' }
	}
] as const;

/** Every part that reads an app colour: the sign-in page in the states with their own action, the menu, the hand-written card. */
const views = ['', 'signing-in', 'login-failed', 'no-access', 'menu=', 'sign-in-card=signed-out'];

/** The colours every element of the page and its two pseudo elements are painted in. */
const paintOf = (page: Page) =>
	page.evaluate(() =>
		[...document.body.querySelectorAll('*')].flatMap((node) =>
			[null, '::before', '::after'].map((pseudo) => {
				const style = getComputedStyle(node, pseudo);
				return [style.color, style.backgroundColor, style.backgroundImage, style.borderTopColor, style.borderTopStyle];
			})
		)
	);

/** The focus ring of every element the Tab key reaches, in order; a legal link and the hand-written card's name field show the browser's ring, not a kit ring in the app colour. */
async function ringsOf(page: Page) {
	const rings: { kit: boolean; style: string; color: string }[] = [];
	for (;;) {
		await page.keyboard.press('Tab');
		const ring = await page.evaluate(() => {
			const focused = document.activeElement;
			if (!focused || focused === document.body) return null;
			const style = getComputedStyle(focused);
			return { kit: !focused.matches('nav a, #name'), style: style.outlineStyle, color: style.outlineColor };
		});
		if (!ring) return rings;
		rings.push(ring);
	}
}

/** The colour a declared expression such as `var(--text)` resolves to inside the element `within` selects. */
const colourOf = async (page: Page, expression: string, within?: string) =>
	(await resolveStyle(page, { color: expression }, ['color'], within)).color;

for (const consumer of consumerNames) {
	test.describe(consumerTitle('the app colour', consumer), () => {
		const { words, route } = useConsumer(consumer);

		async function open(page: Page, view: string, css: string): Promise<void> {
			await page.goto(`${origin}/?${view}`);
			await expect(page.getByRole('navigation', { name: words['legalLinks.name'] }).first()).toBeVisible();
			await page.addStyleTag({ content: css });
		}

		for (const colorScheme of colorSchemes) {
			for (const { sets, behaviour, css, spelledOut, shown } of appColours) {
				test(`a page that sets ${sets} ${behaviour} in ${colorScheme}`, async ({ page }) => {
					await page.emulateMedia({ colorScheme });
					await route(page.context());
					for (const view of views) {
						await open(page, view, css);
						const accent = await colourOf(page, shown.accent);
						const paint = await paintOf(page);
						const rings = await ringsOf(page);
						const kitRings = rings.filter(({ kit }) => kit);
						expect(kitRings.length).toBeGreaterThan(0);
						for (const ring of kitRings) expect(ring).toEqual({ kit: true, style: 'solid', color: accent });
						if (spelledOut === null) continue;

						await open(page, view, `${css} ${spelledOut}`);
						expect(paint).toEqual(await paintOf(page));
						expect(rings).toEqual(await ringsOf(page));
					}
				});

				test(`a page that sets ${sets} fills the primary action and dots the checked radio in ${colorScheme}`, async ({
					page
				}) => {
					await page.emulateMedia({ colorScheme });
					await route(page.context());
					await open(page, '', css);
					const accent = await colourOf(page, shown.accent);
					const action = page.getByRole('link', { name: words['signIn.logIn'] });
					await expect(action).toHaveCSS('background-color', accent);
					await expect(action).toHaveCSS('border-top-color', accent);
					await expect(action).toHaveCSS('color', await colourOf(page, shown.onAccent));
					await expect(page.getByRole('main')).toHaveCSS('border-top-style', 'solid');
					const primaryDisc = page.getByRole('main').locator('xpath=preceding-sibling::*').nth(1);
					await expect(primaryDisc).toHaveCSS('background-color', await colourOf(page, shown.primary));

					await open(page, 'menu=', css);
					const radio = page.getByRole('radio', { name: words['account.followSystem'] });
					await expect(radio).toHaveCSS('border-top-color', accent);
					expect((await computedOf(radio, ['background-image']))['background-image']).toContain(`${accent} 0px`);
				});
			}

			test(`a page that sets all three draws the card border, upper wordmark edge and grid in --primary and the lower edge and glow in --accent in ${colorScheme}`, async ({
				page
			}) => {
				await page.emulateMedia({ colorScheme });
				await route(page.context());
				await open(page, '', ':root {}');
				const card = page.getByRole('main');
				const edgeColour = (pseudo: string) =>
					card.locator('[data-text]').evaluate((node, edge) => getComputedStyle(node, edge).color, pseudo);
				expect(await edgeColour('::before')).toBe(await colourOf(page, 'var(--primary)'));
				expect(await edgeColour('::after')).toBe(await colourOf(page, 'var(--accent)'));

				const accentDisc = card.locator('xpath=preceding-sibling::*').nth(2);
				await expect(accentDisc).toHaveCSS('background-color', await colourOf(page, 'var(--accent)'));

				// The border and the grid mix --primary with another colour, so they are told apart by what moves them.
				const grid = card.locator('xpath=preceding-sibling::*').nth(0);
				const mixed = async () => ({
					border: (await computedOf(card, ['border-top-color']))['border-top-color'],
					grid: (await computedOf(grid, ['background-color']))['background-color']
				});
				const before = await mixed();
				await page.addStyleTag({ content: ':root { --accent: var(--text); }' });
				expect(await mixed()).toEqual(before);
				await page.addStyleTag({ content: ':root { --primary: var(--text); }' });
				const after = await mixed();
				expect(after.border).not.toBe(before.border);
				expect(after.grid).not.toBe(before.grid);
			});

			const regionTheme = colorScheme === 'light' ? 'dark' : 'light';
			test(`the stand-in takes the ink of a ${regionTheme} region on a ${colorScheme} page`, async ({ page }) => {
				await page.emulateMedia({ colorScheme });
				await route(page.context());
				const openInRegion = async (view: string) => {
					await open(page, view, appColours[0].css);
					await page.evaluate((theme) => {
						const region = document.createElement('div');
						region.id = 'region';
						region.dataset.theme = theme;
						region.append(...document.body.children);
						document.body.append(region);
					}, regionTheme);
					const ink = await colourOf(page, 'var(--text)', '#region');
					expect(ink).not.toBe(await colourOf(page, 'var(--text)'));
					return ink;
				};

				let ink = await openInRegion('');
				const action = page.getByRole('link', { name: words['signIn.logIn'] });
				await expect(action).toHaveCSS('background-color', ink);
				await expect(action).toHaveCSS('color', await colourOf(page, 'var(--bg)', '#region'));
				const primaryDisc = page.getByRole('main').locator('xpath=preceding-sibling::*').nth(1);
				await expect(primaryDisc).toHaveCSS('background-color', ink);
				await page.keyboard.press('Tab');
				await expect(action).toHaveCSS('outline-color', ink);

				ink = await openInRegion('menu=');
				await expect(page.getByRole('radio', { name: words['account.followSystem'] })).toHaveCSS('border-top-color', ink);
				await page.keyboard.press('Tab');
				await expect(page.getByRole('link', { name: 'Alex mcExample' })).toHaveCSS('outline-color', ink);
			});
		}
	});
}
