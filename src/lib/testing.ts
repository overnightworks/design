import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { templates, type Template } from './words/templates.js';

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
	/** The app's own generated `templates`, whole; the kit's are always compared. A language the kit does not offer is a usage error. */
	words?: Readonly<Record<string, Readonly<Record<string, Template>>>>;
	/** A selector for the one region to check; the page-wide scroll finding stays page-wide. */
	root?: string;
	/** Selectors of the boxes allowed to reach past their surroundings: no element around one is reported for it, while the box and each element inside it are still measured against their own width. */
	allowOverflow?: readonly string[];
	/** Selectors of the regions allowed to overflow with everything inside them, for a box whose own decoration reaches past it; an element in both lists is excused whole. */
	allowOverflowWithContent?: readonly string[];
	/** Selectors of the regions that hold user content, whose text is not compared with the words. */
	userContent?: readonly string[];
}

/**
 * Runs the render pass on the page the app has awaited its own ready sign on, and throws one error
 * that lists every finding with its place. A `root` that matches no element, several, or one element that is itself
 * hidden throws a usage error.
 */
export async function assertRenderPass(
	page: RenderPassPage,
	{ language, keys = [], words = {}, root, allowOverflow = [], allowOverflowWithContent = [], userContent = [] }: RenderPassOptions
): Promise<void> {
	const options = { language, keys, kitWords: templates, words, root: root ?? null, allowOverflow, allowOverflowWithContent, userContent };
	const script = await readFile(fileURLToPath(import.meta.resolve('#render-pass')), 'utf8');
	// The script is one exported function beside its helpers, so the page runs it as the body of one expression, without a module loader.
	const findings = await page.evaluate(
		`(async () => {\n${script.replace(/^export default /m, '')}\nreturn renderPass(${JSON.stringify(options)});\n})()`
	);
	if (findings.length > 0) {
		throw new Error(`Render pass findings (${language}):\n- ${findings.join('\n- ')}`);
	}
}
