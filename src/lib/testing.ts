import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { languages, loadWords, sourceLanguage } from './words/index.js';

export { standardSizes } from './standardSizes.js';

/** What the check asks of the page and its options: a Playwright `Page` or `Frame` fits. */
export interface RenderPassPage {
	evaluate(expression: string): Promise<string[]>;
}

/** A word as a generated module holds it: a text, a text with gaps, or a text with marked parts. */
export type Word = string | ((gaps: never) => string) | readonly (string | { readonly marker: string; readonly text: string })[];

export interface RenderPassOptions {
	/** The language the page shows; the region's `lang` must equal it. */
	language: string;
	/** The app's own catalog keys; the kit's are always checked. */
	keys?: readonly string[];
	/** A selector for the one region to check; the page-wide scroll finding stays page-wide. */
	root?: string;
	/** The app's own words, by language: the generated module's values. A language the kit does not offer is a usage error. */
	words?: Readonly<Record<string, readonly Word[]>>;
	/** Selectors of the regions allowed to overflow. */
	allowOverflow?: readonly string[];
	/** Selectors of the regions that hold user content, whose text is not compared with the words. */
	userContent?: readonly string[];
}

/** Every gap of a word reads as `{name}`, as in a catalog. */
const gapNames = new Proxy({}, { get: (_, name) => `{${String(name)}}` });

function templateOf(word: Word): string {
	if (typeof word === 'string') {
		return word;
	}
	return typeof word === 'function'
		? (word as (gaps: object) => string)(gapNames)
		: word.map((part) => (typeof part === 'string' ? part : part.text)).join('');
}

/** The kit's words and the app's own, as the texts of each language the kit offers. */
async function wordsOfLanguages(own: Readonly<Record<string, readonly Word[]>>): Promise<Record<string, string[]>> {
	const [unknown] = Object.keys(own).filter((name) => !(languages as readonly string[]).includes(name));
	if (unknown !== undefined) {
		throw new Error(`The render pass words name the language "${unknown}", which the kit does not offer: ${languages.join(', ')}.`);
	}
	return Object.fromEntries(
		await Promise.all(
			languages.map(async (language) => [
				language,
				[...Object.values(await loadWords(language)), ...(own[language] ?? [])].map(templateOf)
			])
		)
	);
}

/**
 * Runs the render pass on the page the app has awaited its own ready sign on, and throws one error
 * that lists every finding with its place. A `root` that matches no element or several throws a usage error.
 */
export async function assertRenderPass(
	page: RenderPassPage,
	{ language, keys = [], words = {}, root, allowOverflow = [], userContent = [] }: RenderPassOptions
): Promise<void> {
	const kitKeys = Object.keys(await loadWords(sourceLanguage));
	const options = {
		language,
		keys: [...kitKeys, ...keys],
		words: await wordsOfLanguages(words),
		root: root ?? null,
		allowOverflow,
		userContent
	};
	const script = await readFile(fileURLToPath(import.meta.resolve('#render-pass')), 'utf8');
	// The script is one exported function beside its helpers, so the page runs it as the body of one expression, without a module loader.
	const findings = await page.evaluate(
		`(async () => {\n${script.replace(/^export default /m, '')}\nreturn renderPass(${JSON.stringify(options)});\n})()`
	);
	if (findings.length > 0) {
		throw new Error(`Render pass findings (${language}):\n- ${findings.join('\n- ')}`);
	}
}
