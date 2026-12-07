import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { loadWords, sourceLanguage } from './words/index.js';

export { standardSizes } from './standardSizes.js';

/** What the check asks of the page and its options: a Playwright `Page` or `Frame` fits. */
export interface RenderPassPage {
	evaluate(expression: string): Promise<string[]>;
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
	const options = { language, keys: [...kitKeys, ...keys], root: root ?? null, allowOverflow };
	const script = await readFile(fileURLToPath(import.meta.resolve('#render-pass')), 'utf8');
	// The script is one exported function beside its helpers, so the page runs it as the body of one expression, without a module loader.
	const findings = await page.evaluate(
		`(async () => {\n${script.replace(/^export default /m, '')}\nreturn renderPass(${JSON.stringify(options)});\n})()`
	);
	if (findings.length > 0) {
		throw new Error(`Render pass findings (${language}):\n- ${findings.join('\n- ')}`);
	}
}
