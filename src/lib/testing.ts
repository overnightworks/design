import renderPass from '#render-pass';
import { loadWords, sourceLanguage } from './words/index.js';

/** The two sizes of "The render pass" in docs/languages.md; an app may check more. */
export const standardSizes = [
	{ width: 390, height: 844 },
	{ width: 1280, height: 800 }
] as const;

/** What the check asks of the page and its options: a Playwright `Page` or `Frame` fits. */
export interface RenderPassPage {
	evaluate(
		pageFunction: (options: RenderPassPageOptions) => Promise<string[]>,
		options: RenderPassPageOptions
	): Promise<string[]>;
}

interface RenderPassPageOptions {
	language: string;
	keys: readonly string[];
	root: string | null;
	allowOverflow: readonly string[];
}

export interface RenderPassOptions {
	/** The language the page shows; the region's `lang` must equal it. */
	language: string;
	/** The app's own catalog keys; the kit's are always checked. */
	keys?: readonly string[];
	/** A selector for the one region to check; the page-wide scroll finding stays page-wide. */
	root?: string;
	/** Selectors of the regions allowed to overflow. */
	allowOverflow?: readonly string[];
}

/**
 * Runs the render pass on the page the app has awaited its own ready sign on, and throws one error
 * that lists every finding with its place. A `root` that matches no element or several throws a usage error.
 */
export async function assertRenderPass(
	page: RenderPassPage,
	{ language, keys = [], root, allowOverflow = [] }: RenderPassOptions
): Promise<void> {
	const kitKeys = Object.keys(await loadWords(sourceLanguage));
	const findings = await page.evaluate(renderPass, { language, keys: [...kitKeys, ...keys], root: root ?? null, allowOverflow });
	if (findings.length > 0) {
		throw new Error(`Render pass findings (${language}):\n- ${findings.join('\n- ')}`);
	}
}
