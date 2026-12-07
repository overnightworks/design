/**
 * The render pass of docs/languages.md, run in the page by `overnightworks-design/testing` and `design.testing`.
 * The wrappers send this whole script to the page, drop the keyword that exports the function and call it once,
 * so the helpers beside it stay inside that call and nothing is left on the page.
 * The function returns one finished line per finding, each with its place; the wrappers join the lines into one error.
 */

const textProblems = [
	{ name: '[object Object]', pattern: /\[object Object\]/ },
	{ name: 'function source', pattern: /=>|\bfunction\s*\(/ }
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
			.filter(({ pattern }) => attribute === null && pattern.test(text))
			.map(({ name }) => `${name}: ${place(element)}`)
	]);
}

/** @param {string} text */
function foldWhitespace(text) {
	return text.replace(/\s+/g, ' ').trim();
}

/**
 * Whether a folded text equals a value of the words: a value without gaps by lookup, a value with gaps by a pattern
 * that takes each gap as any text.
 * @param {readonly string[]} values
 * @returns {(text: string) => boolean}
 */
function wordsMatcher(values) {
	/** @type {Set<string>} */
	const exact = new Set();
	/** @type {RegExp[]} */
	const patterns = [];
	for (const parts of values.map((value) => foldWhitespace(value).split(/\{[^{}]*\}/))) {
		if (parts.length === 1) {
			exact.add(parts[0]);
		} else {
			patterns.push(new RegExp(`^${parts.map((part) => part.replace(/[\\^$.*+?()[\]{}|]/g, '\\$&')).join('.*')}$`, 'u'));
		}
	}
	return (text) => exact.has(text) || patterns.some((pattern) => pattern.test(text));
}

/**
 * The texts that equal a value of another language's words, unless the page's own language's words hold an equal one.
 * A text without a letter and a text inside a region of user content are not compared.
 * @param {ReturnType<typeof visibleTexts>} texts
 * @param {string} language
 * @param {Readonly<Record<string, readonly string[]>>} words
 * @param {readonly string[]} userContent
 */
function languageFindings(texts, language, words, userContent) {
	const matchers = Object.entries(words).map(([name, values]) => ({ name, matches: wordsMatcher(values) }));
	return texts.flatMap(({ element, attribute, text }) => {
		const folded = foldWhitespace(text);
		if (
			!/\p{L}/u.test(folded) ||
			userContent.some((selector) => element.closest(selector) !== null) ||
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
	const isAllowed = (/** @type {Element} */ element) =>
		allowOverflow.some((selector) => element.closest(selector) !== null);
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
 * @param {{
 *   language: string,
 *   keys: readonly string[],
 *   words: Readonly<Record<string, readonly string[]>>,
 *   root: string | null,
 *   allowOverflow: readonly string[],
 *   userContent: readonly string[]
 * }} options `words` holds the values of each language's words, a gap written as `{name}`. `root` is a selector for the one region to check, or null for the whole page. `allowOverflow` lists the selectors of regions that may overflow, `userContent` those of regions whose text is not compared with the words.
 * @returns {Promise<string[]>}
 */
export default async function renderPass({ language, keys, words, root, allowOverflow, userContent }) {
	await document.fonts.ready;
	const regions = [...document.querySelectorAll(root ?? ':root')];
	if (regions.length !== 1) {
		throw new Error(`The render pass root ${root} matches ${regions.length} elements, and must match exactly one.`);
	}
	const [region] = regions;
	const findings = [];
	const actualLanguage = region.getAttribute('lang');
	if (actualLanguage !== language) {
		findings.push(`lang is ${JSON.stringify(actualLanguage)}, expected "${language}": ${place(region)}`);
	}
	const texts = visibleTexts(region);
	findings.push(
		...textFindings(texts, new Set(keys)),
		...languageFindings(texts, language, words, userContent),
		...overflowFindings(region, allowOverflow)
	);
	const page = document.documentElement;
	if (page.scrollWidth > page.clientWidth) {
		findings.push(`the page scrolls sideways, scroll width ${page.scrollWidth} above client width ${page.clientWidth}`);
	}
	return findings;
}
