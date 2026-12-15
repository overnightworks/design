/**
 * The render pass of docs/languages.md, run in the page by `overnightworks-design/testing` and `design.testing`.
 * The wrappers send this whole script to the page, drop the keyword that exports the function and call it once,
 * so the helpers beside it stay inside that call and nothing is left on the page.
 * The function returns one finished line per finding, each with its place; the wrappers join the lines into one error.
 */

const functionHead = /\bfunction\s*(?:\*\s*)?(?:[\p{L}\p{N}_$]+\s*)?\(/u;
const blockStart = /\)\s*\{/;
const classHead = /\bclass(?:\s+[\p{L}\p{N}_$]+)?(\s*\{|\s+extends\b)/u;
const functionSourcePatterns = [
	/\)\s*=>/,
	/[\p{L}\p{N}_$]\s*=>\s*\{/u
];

/**
 * A function declaration's parameter list ends at some `)` followed by `{`. The first head's rest holds every later head's,
 * so one search past the first head decides, and no head is searched twice.
 * @param {string} text
 */
function holdsFunctionDeclaration(text) {
	const head = functionHead.exec(text);
	return head !== null && blockStart.test(text.slice(head.index + head[0].length));
}

/**
 * A class body opens right after the head, or at some `{` after `extends`. The first head decides: a head that finds no `{`
 * after it leaves every later head none either.
 * @param {string} text
 */
function holdsClass(text) {
	const head = classHead.exec(text);
	return head !== null && (head[1].endsWith('{') || text.includes('{', head.index + head[0].length));
}

const textProblems = [
	{ name: '[object Object]', matches: (/** @type {string} */ text) => text.includes('[object Object]') },
	{
		name: 'function source',
		matches: (/** @type {string} */ text) =>
			holdsFunctionDeclaration(text) || holdsClass(text) || functionSourcePatterns.some((pattern) => pattern.test(text))
	}
];
const textAttributes = new Set(['aria-label', 'title', 'placeholder', 'alt']);
const buttonInputs = 'input[type=submit i], input[type=button i], input[type=reset i]';
const subpixel = 0.5;

/** @param {Element} element */
function place(element) {
	const classes = [...element.classList].map((name) => '.' + name).join('');
	return `${element.localName}${element.id.replace(/^(?=.)/, '#')}${classes}`;
}

/**
 * A key's token is bounded by any character a sentence puts around a word, and by periods at either end.
 * @param {string} text
 * @param {ReadonlySet<string>} keySet
 */
function keysIn(text, keySet) {
	const tokens = [...text.matchAll(/[\p{L}\p{N}_-]+(?:\.+[\p{L}\p{N}_-]+)*/gu)].map(([token]) => token);
	return [...new Set(tokens.filter((token) => keySet.has(token)))];
}

/** @param {Element | null | undefined} element */
function isRendered(element) {
	return element?.checkVisibility({ visibilityProperty: true });
}

/**
 * A hidden element is `display: none` itself or inside such an element, or has `visibility` other than visible; an element
 * with `display: contents` has no box of its own and is not hidden.
 * @param {Element} element
 */
function isHidden(element) {
	if (getComputedStyle(element).visibility !== 'visible') {
		return true;
	}
	/** @type {Element | null} */
	let node = element;
	while (node !== null) {
		if (getComputedStyle(node).display === 'none') {
			return true;
		}
		node = node.parentElement;
	}
	return false;
}

/**
 * @param {Element} element
 * @param {readonly string[]} selectors
 */
function insideAny(element, selectors) {
	return selectors.some((selector) => element.closest(selector) !== null);
}

/**
 * Chromium reports every option of a closed select as not visible, yet the selected one is the select's label.
 * @param {Element} element
 */
function showsText(element) {
	return (
		isRendered(element) ||
		(element instanceof HTMLOptionElement && element.selected && isRendered(element.closest('select')))
	);
}

/**
 * The visible texts of a region: each element's own texts and its text attributes, the attribute named or null.
 * @param {Element} region
 * @returns {{ element: Element, attribute: string | null, text: string }[]}
 */
function visibleTexts(region) {
	const texts = [];
	for (const element of [region, ...region.querySelectorAll('*')].filter(showsText)) {
		for (const { data } of [...element.childNodes].filter((node) => node instanceof Text)) {
			texts.push({ element, attribute: null, text: data });
		}
		const isTextAttribute = (/** @type {Attr} */ { name }) =>
			textAttributes.has(name) || (name === 'value' && element.matches(buttonInputs));
		for (const { name, value } of isRendered(element) ? [...element.attributes].filter(isTextAttribute) : []) {
			texts.push({ element, attribute: name, text: value });
		}
	}
	return texts;
}

/** @param {string | null} attribute */
function inAttribute(attribute) {
	return attribute === null ? '' : ` in ${attribute}`;
}

/**
 * The catalog keys and unrendered values in the visible texts.
 * @param {ReturnType<typeof visibleTexts>} texts
 * @param {ReadonlySet<string>} keySet
 */
function textFindings(texts, keySet) {
	return texts.flatMap(({ element, attribute, text }) => [
		...keysIn(text, keySet).map((key) => `catalog key ${key}${inAttribute(attribute)}: ${place(element)}`),
		...textProblems
			.filter(({ matches }) => attribute === null && matches(text))
			.map(({ name }) => `${name}: ${place(element)}`)
	]);
}

/** @param {string} text */
function foldWhitespace(text) {
	return text.replace(/\s+/g, ' ').trim();
}

/**
 * @typedef {Readonly<Record<string, Readonly<Record<string, string | Readonly<Record<string, string>>>>>>} WordTable
 * Each language's catalog texts by key: a text, or a plural family's sentences by category. A gap reads `{name}`,
 * a literal brace is doubled.
 */

const writtenNumber = String.raw`[0-9]+(?:[.,\s][0-9]+)*`;

/**
 * A template's literal text and its pattern: a `{count}` gap matches a written number, any other gap any text, and
 * `{{` and `}}` read as single braces.
 * @param {string} template
 */
function parsedTemplate(template) {
	let text = '';
	let pattern = '';
	let hasGap = false;
	for (const [index, piece] of foldWhitespace(template).split(/(\{\{|\}\}|\{[^{}]*\})/).entries()) {
		const literal = index % 2 === 0 ? piece : { '{{': '{', '}}': '}' }[piece];
		if (literal === undefined) {
			hasGap = true;
			pattern += piece === '{count}' ? writtenNumber : '.*';
		} else {
			text += literal;
			pattern += literal.replace(/[\\^$.*+?()[\]{}|]/g, String.raw`\$&`);
		}
	}
	return { text, pattern, hasGap };
}

/**
 * Whether a folded text equals a template: one without gaps by lookup, one with gaps by a pattern. A template with
 * no letter outside its gaps matches nothing.
 * @param {readonly string[]} templates
 * @returns {(text: string) => boolean}
 */
function templatesMatcher(templates) {
	/** @type {Set<string>} */
	const exact = new Set();
	/** @type {RegExp[]} */
	const patterns = [];
	for (const { text, pattern, hasGap } of templates.map(parsedTemplate).filter(({ text }) => /\p{L}/u.test(text))) {
		if (hasGap) {
			patterns.push(new RegExp(`^${pattern}$`, 'u'));
		} else {
			exact.add(text);
		}
	}
	return (text) => exact.has(text) || patterns.some((pattern) => pattern.test(text));
}

/** @param {WordTable[string]} table */
function templatesOf(table) {
	return Object.values(table).flatMap((word) => (typeof word === 'string' ? [word] : Object.values(word)));
}

/**
 * The texts that equal a text of another language's words, unless a text of the page's own language's words equals
 * it. A text without a letter and a text inside a region of user content are not compared.
 * @param {ReturnType<typeof visibleTexts>} texts
 * @param {string} language
 * @param {{ name: string, matches: (text: string) => boolean }[]} matchers
 * @param {readonly string[]} userContent
 */
function languageFindings(texts, language, matchers, userContent) {
	return texts.flatMap(({ element, attribute, text }) => {
		const folded = foldWhitespace(text);
		if (
			!/\p{L}/u.test(folded) ||
			insideAny(element, userContent) ||
			matchers.some(({ name, matches }) => name === language && matches(folded))
		) {
			return [];
		}
		return matchers
			.filter(({ name, matches }) => name !== language && matches(folded))
			.map(({ name }) => `text of ${JSON.stringify(name)}${inAttribute(attribute)}: ${place(element)}`);
	});
}

/**
 * Firefox sizes the rows of a collapsed-border table half a border narrower than their content:
 * they are measured against the table, a cell is not.
 * @param {Element} element
 */
function fittingWidth(element) {
	const table = element.matches('tr, thead, tbody, tfoot') ? element.closest('table') : null;
	const collapsed = table && getComputedStyle(table).borderCollapse === 'collapse';
	return collapsed ? Math.max(element.clientWidth, table.offsetWidth) : element.clientWidth;
}

/**
 * Whether one of the rects lies past an edge of the element's box.
 * @param {Element} element
 * @param {readonly DOMRect[]} rects
 */
function pastBox(element, rects) {
	const start = element.getBoundingClientRect().left + element.clientLeft;
	const end = start + fittingWidth(element);
	return rects.some(({ left, right }) => left < start - subpixel || right > end + subpixel);
}

/** @param {Element} element */
function hidesOverflow(element) {
	return ['hidden', 'clip'].includes(getComputedStyle(element).overflowX);
}

/**
 * Whether an element hides or scrolls what lies past its edge, so that its content never reaches the region around it.
 * @param {Element} element
 */
function clipsOwnOverflow(element) {
	return getComputedStyle(element).overflowX !== 'visible';
}

/**
 * Whether an element scrolls its overflow or ends it with an ellipsis, which an ellipsis only draws on a box that
 * clips; such an element needs no finding for its own box.
 * @param {Element} element
 */
function showsOwnOverflowByDesign(element) {
	const { overflowX, textOverflow } = getComputedStyle(element);
	return ['auto', 'scroll'].includes(overflowX) || (textOverflow === 'ellipsis' && clipsOwnOverflow(element));
}

/**
 * The boxes and the texts inside an element, without the subtrees of the allowed regions and without the content
 * of a descendant that clips its own overflow, which still counts with its own box.
 * @param {Element} element
 * @param {(inner: Element) => boolean} isAllowed
 * @returns {Node[]}
 */
function contentNodes(element, isAllowed) {
	return [...element.childNodes].flatMap((node) => {
		if (node instanceof Text) {
			return [node];
		}
		if (!(node instanceof Element) || isAllowed(node)) {
			return [];
		}
		return clipsOwnOverflow(node) ? [node] : [node, ...contentNodes(node, isAllowed)];
	});
}

/**
 * The rects of a box or word; an element without a box, a blank text and the text of a hidden element take none.
 * @param {Node} node
 */
function rectsOf(node) {
	if (node instanceof Element) {
		return [...node.getClientRects()];
	}
	const range = document.createRange();
	range.selectNodeContents(node);
	return node.textContent?.trim() && isRendered(node.parentElement) ? [...range.getClientRects()] : [];
}

/**
 * Whether the element's own content, without the allowed regions in it and without the content of the descendants
 * that clip their own overflow, reaches past its box. A region that clips its own overflow hides what lies past its
 * edge, which is a finding only where a word of it is cut.
 * @param {Element} element
 * @param {(inner: Element) => boolean} isAllowed
 */
function overflowsByItself(element, isAllowed) {
	const clips = hidesOverflow(element);
	if (!clips && ![...element.querySelectorAll('*')].some(isAllowed)) {
		return true;
	}
	const nodes = contentNodes(element, isAllowed).filter(
		(node) => !clips || node instanceof Text || clipsOwnOverflow(/** @type {Element} */ (node))
	);
	return pastBox(element, nodes.flatMap(rectsOf));
}

/**
 * An element holds the overflow of its descendants, so only the innermost one names the cause. An allowed region
 * and what it holds never count, and an element is measured without them: an allowed child never reports its parent,
 * and the parent's own overflow is still reported.
 * @param {Element} region
 * @param {readonly string[]} allowOverflow
 */
function overflowFindings(region, allowOverflow) {
	const isAllowed = (/** @type {Element} */ element) => insideAny(element, allowOverflow);
	const overflowing = [region, ...region.querySelectorAll('*')]
		.filter((element) => isRendered(element) && !isAllowed(element))
		.filter((element) => element !== document.documentElement && element.clientWidth > 1)
		.filter((element) => element.scrollWidth > fittingWidth(element))
		.filter((element) => !showsOwnOverflowByDesign(element))
		.filter((element) => overflowsByItself(element, isAllowed));
	return overflowing
		.filter((outer) => ![...outer.querySelectorAll('*')].some((inner) => overflowing.includes(inner)))
		.map((element) => `scroll width ${element.scrollWidth} above client width ${element.clientWidth}: ${place(element)}`);
}

/**
 * The kit's words and the app's, joined by language, each as one matcher of its texts.
 * A language the kit's words lack is a usage error.
 * @param {WordTable} kitWords
 * @param {WordTable} words
 */
function matchersOf(kitWords, words) {
	const unknown = Object.keys(words).find((name) => !Object.hasOwn(kitWords, name));
	if (unknown !== undefined) {
		throw new Error(
			`The render pass words name the language "${unknown}", which the kit does not offer: ${Object.keys(kitWords).join(', ')}.`
		);
	}
	return Object.entries(kitWords).map(([name, table]) => ({
		name,
		matches: templatesMatcher([...templatesOf(table), ...templatesOf(words[name] ?? {})])
	}));
}

/**
 * @param {{
 *   language: string,
 *   keys: readonly string[],
 *   kitWords: WordTable,
 *   words: WordTable,
 *   root: string | null,
 *   allowOverflow: readonly string[],
 *   userContent: readonly string[]
 * }} options `kitWords` and `words` are the kit's and the app's generated words, whole; the kit's keys are the keys of `kitWords`, `keys` the app's own. `root` is a selector for the one region to check, or null for the whole page. `allowOverflow` lists the selectors of regions that may overflow, `userContent` those of regions whose text is not compared with the words.
 * @returns {Promise<string[]>}
 */
export default async function renderPass({ language, keys, kitWords, words, root, allowOverflow, userContent }) {
	await document.fonts.ready;
	const selector = root ?? ':root';
	const regions = [...document.querySelectorAll(selector)];
	if (regions.length !== 1) {
		throw new Error(`The render pass root ${selector} matches ${regions.length} elements, and must match exactly one.`);
	}
	const [region] = regions;
	if (isHidden(region)) {
		throw new Error(`The render pass root ${selector} matches a hidden element, and must match a visible one.`);
	}
	const matchers = matchersOf(kitWords, words);
	const findings = [];
	const actualLanguage = region.getAttribute('lang');
	if (actualLanguage !== language) {
		findings.push(`lang is ${JSON.stringify(actualLanguage)}, expected "${language}": ${place(region)}`);
	}
	const texts = visibleTexts(region);
	const keySet = new Set([...Object.values(kitWords).flatMap((table) => Object.keys(table)), ...keys]);
	findings.push(
		...textFindings(texts, keySet),
		...languageFindings(texts, language, matchers, userContent),
		...overflowFindings(region, allowOverflow)
	);
	const page = document.documentElement;
	if (page.scrollWidth > page.clientWidth) {
		findings.push(`the page scrolls sideways, scroll width ${page.scrollWidth} above client width ${page.clientWidth}`);
	}
	return findings;
}
