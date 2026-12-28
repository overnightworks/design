import type { Locator, Page } from '@playwright/test';
import { expect } from './coverage.ts';

/**
 * Resolves CSS declarations such as `{ color: 'var(--text)' }` to the computed values of the named properties,
 * as an element inside the one `within` selects would compute them.
 */
export function resolveStyle(
	page: Page,
	declarations: Record<string, string>,
	properties: readonly string[],
	within = 'body'
): Promise<Record<string, string>> {
	return page.evaluate(
		([declared, names, parent]) => {
			const probe = document.createElement('div');
			for (const [name, value] of Object.entries(declared)) probe.style.setProperty(name, value);
			document.querySelector(parent)!.append(probe);
			const style = getComputedStyle(probe);
			const resolved = Object.fromEntries(names.map((name) => [name, style.getPropertyValue(name)]));
			probe.remove();
			return resolved;
		},
		[declarations, properties, within] as const
	);
}

/** The smallest height and width of a touch target the kit holds, in CSS pixels. */
export const touchTargetFloor = 44;

/** The reports the consumer page's app callbacks made, in order. */
export const reportsOf = (page: Page) => page.evaluate(() => window.reports);

/** The computed values of the named properties of one element. */
export const computedOf = (element: Locator, properties: readonly string[]) =>
	element.evaluate((node, names) => {
		const style = getComputedStyle(node);
		return Object.fromEntries(names.map((name) => [name, style.getPropertyValue(name)]));
	}, properties);

/** The computed value of a length or number property of one element, as a number. */
export const numberOf = (element: Locator, property: string): Promise<number> =>
	element.evaluate((node, name) => parseFloat(getComputedStyle(node).getPropertyValue(name)), property);

/** The element shows the kit's own focus ring: a solid outline, not the browser's default one. */
export async function expectFocusRing(element: Locator): Promise<void> {
	await expect(element).toBeFocused();
	await expect(element).toHaveCSS('outline-style', 'solid');
	await expect(element).not.toHaveCSS('outline-width', '0px');
}
