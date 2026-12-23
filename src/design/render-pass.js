/**
 * The render pass of docs/languages.md, run in the page by `overnightworks-design/testing` and `design.testing`.
 * The wrappers send this whole script to the page, drop the keyword that exports the function and call it once,
 * so the helpers beside it stay inside that call and nothing is left on the page.
 * The function returns one finished line per finding, each with its place; the wrappers join the lines into one error.
 */

const functionHead = /\bfunction\s*(?:\*\s*)?(?:[\p{L}\p{N}_$]+\s*)?\(/u;
const blockStart = /\)\s*\{/;
const classHead = /\bclass(?:\s+[\p{L}\p{N}_$]+)?(?:\s*\{|\s+extends\b)/u;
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
 * A class head ends in the body's `{` or in `extends`, after which some `{` opens the body. The first head decides: a head
 * that finds no `{` from it on leaves every later head none either.
 * @param {string} text
 */
function holdsClass(text) {
	const head = classHead.exec(text);
	return head !== null && text.includes('{', head.index);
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
/** HTML's phrasing content, by element name. */
const phrasingElements = new Set([
	'a', 'abbr', 'area', 'audio', 'b', 'bdi', 'bdo', 'br', 'button', 'canvas', 'cite', 'code', 'data', 'datalist',
	'del', 'dfn', 'em', 'embed', 'i', 'iframe', 'img', 'input', 'ins', 'kbd', 'label', 'link', 'map', 'mark',
	'math', 'meta', 'meter', 'noscript', 'object', 'output', 'picture', 'progress', 'q', 'ruby', 's', 'samp',
	'script', 'select', 'slot', 'small', 'span', 'strong', 'sub', 'sup', 'svg', 'template', 'textarea', 'time',
	'u', 'var', 'video', 'wbr'
]);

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
 * What an app excuses of an element's overflow: `whole` for an element inside a region that may overflow with its
 * content, `box` for an element that is itself a region that may overflow, the element and each element inside it
 * still measured on their own, and `none` for any other element. Both options name an element: it is excused whole.
 * @typedef {'whole' | 'box' | 'none'} Excuse
 * @typedef {(element: Element) => Excuse} ExcuseOf
 * @param {readonly string[]} allowOverflowWithContent
 * @param {readonly string[]} allowOverflow
 * @returns {ExcuseOf}
 */
function excuseOf(allowOverflowWithContent, allowOverflow) {
	return (element) => {
		if (insideAny(element, allowOverflowWithContent)) {
			return 'whole';
		}
		return allowOverflow.some((selector) => element.matches(selector)) ? 'box' : 'none';
	};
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

/**
 * The visible text nodes of a region, in document order, each listed under every element from its parent up to the region.
 * @param {Element} region
 * @returns {Map<Element, Text[]>}
 */
function textNodesByElement(region) {
	/** @type {Map<Element, Text[]>} */
	const byElement = new Map();
	const walker = document.createTreeWalker(region, NodeFilter.SHOW_TEXT);
	for (let node = /** @type {Text | null} */ (walker.nextNode()); node !== null; node = /** @type {Text | null} */ (walker.nextNode())) {
		const parent = /** @type {Element} */ (node.parentElement);
		if (!showsText(parent)) {
			continue;
		}
		for (let holder = parent; ; holder = /** @type {Element} */ (holder.parentElement)) {
			const nodes = byElement.get(holder);
			if (nodes === undefined) {
				byElement.set(holder, [node]);
			} else {
				nodes.push(node);
			}
			if (holder === region) {
				break;
			}
		}
	}
	return byElement;
}

/** @param {Text} node */
function isNotBlank({ data }) {
	return /\S/.test(data);
}

/**
 * Whether an element holds a sentence: two or more non-blank text nodes that no one child holds all of, and only phrasing
 * content inside it. What an `svg` or `math` element holds is its own drawing: neither it nor anything in it holds a
 * sentence, and it is not asked about the element around it.
 * @param {Element} element
 * @param {readonly Text[]} nodes
 */
function holdsSentence(element, nodes) {
	const written = nodes.filter(isNotBlank);
	return (
		element.closest('svg, math') === null &&
		written.length >= 2 &&
		![...element.children].some((child) => written.every((node) => child.contains(node))) &&
		[...element.querySelectorAll(':not(svg *, math *)')].every(({ localName }) => phrasingElements.has(localName))
	);
}

/**
 * The sentences of a region: for each non-blank text node, the text of the smallest element around it that holds a
 * sentence, its nodes, blank ones included, joined in document order with nothing between them.
 * @param {Element} region
 * @returns {{ element: Element, attribute: null, text: string }[]}
 */
function sentences(region) {
	const byElement = textNodesByElement(region);
	const candidates = new Set(
		[...byElement].filter(([element, nodes]) => holdsSentence(element, nodes)).map(([element]) => element)
	);
	const holders = new Set();
	for (const node of (byElement.get(region) ?? []).filter(isNotBlank)) {
		let element = node.parentElement;
		while (element !== null && !candidates.has(element)) {
			element = element.parentElement;
		}
		if (element !== null) {
			holders.add(element);
		}
	}
	return [...holders].map((element) => ({
		element,
		attribute: null,
		text: /** @type {Text[]} */ (byElement.get(element)).map(({ data }) => data).join('')
	}));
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
 * A template's pattern and its literal runs, one before, between and after its gaps: a `{count}` gap matches a written
 * number, any other gap any text, and `{{` and `}}` read as single braces. A gap other than `{count}` can stand for any
 * text, so one letter beside it says nothing about the language: the template is comparable only if a run holds two
 * letters next to each other, and any other template if a run holds a letter.
 * @param {string} template
 */
function parsedTemplate(template) {
	const runs = [''];
	let pattern = '';
	let hasTextGap = false;
	for (const [index, piece] of foldWhitespace(template).split(/(\{\{|\}\}|\{[^{}]*\})/).entries()) {
		const literal = index % 2 === 0 ? piece : { '{{': '{', '}}': '}' }[piece];
		if (literal === undefined) {
			const isCount = piece === '{count}';
			hasTextGap ||= !isCount;
			runs.push('');
			pattern += isCount ? writtenNumber : '.*';
		} else {
			runs[runs.length - 1] += literal;
			pattern += literal.replace(/[\\^$.*+?()[\]{}|]/g, String.raw`\$&`);
		}
	}
	const telling = hasTextGap ? /\p{L}\p{L}/u : /\p{L}/u;
	return { runs, pattern, comparable: runs.some((run) => telling.test(run)) };
}

/**
 * The keys whose comparable templates a folded text equals, each once, in the order of the entries: a template
 * without gaps is found by lookup, one with gaps by a pattern. Any other template matches nothing.
 * @param {readonly (readonly [key: string, template: string])[]} entries
 * @returns {(text: string) => string[]}
 */
function templatesMatcher(entries) {
	/** @type {Map<string, number[]>} */
	const exact = new Map();
	/** @type {{ position: number, pattern: RegExp }[]} */
	const patterns = [];
	for (const [position, [, template]] of entries.entries()) {
		const { runs, pattern, comparable } = parsedTemplate(template);
		if (!comparable) {
			continue;
		}
		if (runs.length > 1) {
			patterns.push({ position, pattern: new RegExp(`^${pattern}$`, 'u') });
		} else {
			exact.set(runs[0], [...(exact.get(runs[0]) ?? []), position]);
		}
	}
	return (text) => {
		const positions = [
			...(exact.get(text) ?? []),
			...patterns.filter(({ pattern }) => pattern.test(text)).map(({ position }) => position)
		].sort((first, second) => first - second);
		return [...new Set(positions.map((position) => entries[position][0]))];
	};
}

/**
 * A table's templates, each with its key: a plural family has one for each of its sentences.
 * @param {WordTable[string]} table
 */
function templatesOf(table) {
	return Object.entries(table).flatMap(([key, word]) =>
		(typeof word === 'string' ? [word] : Object.values(word)).map((template) => /** @type {const} */ ([key, template]))
	);
}

/**
 * The texts that equal a text of another language's words, unless a text of the page's own language's words equals
 * it, each with the keys of that language it equals. A text without a letter and a text inside a region of user content
 * are not compared, and an element's line is named once.
 * @param {ReturnType<typeof visibleTexts>} texts
 * @param {string} language
 * @param {{ name: string, keysOf: (text: string) => string[] }[]} matchers
 * @param {readonly string[]} userContent
 */
function languageFindings(texts, language, matchers, userContent) {
	const found = texts.flatMap(({ element, attribute, text }) => {
		const folded = foldWhitespace(text);
		if (
			!/\p{L}/u.test(folded) ||
			insideAny(element, userContent) ||
			matchers.some(({ name, keysOf }) => name === language && keysOf(folded).length > 0)
		) {
			return [];
		}
		return matchers
			.filter(({ name }) => name !== language)
			.map(({ name, keysOf }) => ({ name, keys: keysOf(folded) }))
			.filter(({ keys }) => keys.length > 0)
			.map(({ name, keys }) => ({
				element,
				line: `text of ${JSON.stringify(name)} (${keys.join(', ')})${inAttribute(attribute)}: ${place(element)}`
			}));
	});
	return found
		.filter(({ element, line }, index) => found.findIndex((other) => other.element === element && other.line === line) === index)
		.map(({ line }) => line);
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
 * The boxes and the texts inside an element, without the subtrees of the excused elements and without the content
 * of a descendant that clips its own overflow, which still counts with its own box.
 * @param {Element} element
 * @param {ExcuseOf} excuse
 * @returns {Node[]}
 */
function contentNodes(element, excuse) {
	return [...element.childNodes].flatMap((node) => {
		if (node instanceof Text) {
			return [node];
		}
		if (!(node instanceof Element) || excuse(node) !== 'none') {
			return [];
		}
		return clipsOwnOverflow(node) ? [node] : [node, ...contentNodes(node, excuse)];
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
 * Whether the element's own content, without the excused elements in it and without the content of the descendants
 * that clip their own overflow, reaches past its box. A region that clips its own overflow hides what lies past its
 * edge, which is a finding only where a word of it is cut.
 * @param {Element} element
 * @param {ExcuseOf} excuse
 */
function overflowsByItself(element, excuse) {
	const clips = hidesOverflow(element);
	if (!clips && ![...element.querySelectorAll('*')].some((inner) => excuse(inner) !== 'none')) {
		return true;
	}
	const nodes = contentNodes(element, excuse).filter(
		(node) => !clips || node instanceof Text || clipsOwnOverflow(/** @type {Element} */ (node))
	);
	return pastBox(element, nodes.flatMap(rectsOf));
}

/**
 * Whether an excused box lies between an element and a descendant, which keeps the descendant's overflow from the
 * element: an excused box does not count toward the elements around it.
 * @param {Element} outer
 * @param {Element} inner
 * @param {ExcuseOf} excuse
 */
function excusedBetween(outer, inner, excuse) {
	for (let node = inner; node !== outer; node = /** @type {Element} */ (node.parentElement)) {
		if (excuse(node) !== 'none') {
			return true;
		}
	}
	return false;
}

/**
 * An element holds the overflow of its descendants, so only the innermost one names the cause. An element inside a
 * region that may overflow with its content never counts. A region that may overflow itself counts toward no element
 * around it and is measured like any other: its own findings hide no finding outside it, and the parent's own overflow
 * is still reported, measured without the excused elements.
 * @param {Element} region
 * @param {ExcuseOf} excuse
 */
function overflowFindings(region, excuse) {
	const overflowing = [region, ...region.querySelectorAll('*')]
		.filter((element) => isRendered(element) && excuse(element) !== 'whole')
		.filter((element) => element !== document.documentElement && element.clientWidth > 1)
		.filter((element) => element.scrollWidth > fittingWidth(element))
		.filter((element) => !showsOwnOverflowByDesign(element))
		.filter((element) => overflowsByItself(element, excuse));
	return overflowing
		.filter(
			(outer) =>
				!overflowing.some((inner) => inner !== outer && outer.contains(inner) && !excusedBetween(outer, inner, excuse))
		)
		.map((element) => `scroll width ${element.scrollWidth} above client width ${element.clientWidth}: ${place(element)}`);
}

/**
 * The browser names no option when it refuses a selector, and would refuse it only once an element is tested against it,
 * so every selector is parsed before anything is measured.
 * @param {Record<string, readonly string[]>} selectorsByOption
 */
function refuseUnparsableSelectors(selectorsByOption) {
	const empty = document.createDocumentFragment();
	for (const [option, selectors] of Object.entries(selectorsByOption)) {
		for (const selector of selectors) {
			try {
				empty.querySelector(selector);
			} catch {
				throw new Error(`The render pass ${option} selector ${selector} is not a selector the browser can parse.`);
			}
		}
	}
}

/**
 * The kit's words and the app's, joined by language, each as one matcher of its texts' keys.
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
		keysOf: templatesMatcher([...templatesOf(table), ...templatesOf(words[name] ?? {})])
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
 *   allowOverflowWithContent: readonly string[],
 *   userContent: readonly string[]
 * }} options `kitWords` and `words` are the kit's and the app's generated words, whole; the kit's keys are the keys of `kitWords`, `keys` the app's own. `root` is a selector for the one region to check, or null for the whole page. `allowOverflow` lists the selectors of boxes that may reach past their surroundings, each box and the elements inside it still measured on their own width, `allowOverflowWithContent` those of regions that may overflow with everything inside them, `userContent` those of regions whose text is not compared with the words.
 * @returns {Promise<string[]>}
 */
export default async function renderPass({
	language,
	keys,
	kitWords,
	words,
	root,
	allowOverflow,
	allowOverflowWithContent,
	userContent
}) {
	await document.fonts.ready;
	const selector = root ?? ':root';
	refuseUnparsableSelectors({ root: [selector], allowOverflow, allowOverflowWithContent, userContent });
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
		...languageFindings([...texts, ...sentences(region)], language, matchers, userContent),
		...overflowFindings(region, excuseOf(allowOverflowWithContent, allowOverflow))
	);
	const page = document.documentElement;
	if (page.scrollWidth > page.clientWidth) {
		findings.push(`the page scrolls sideways, scroll width ${page.scrollWidth} above client width ${page.clientWidth}`);
	}
	return findings;
}
