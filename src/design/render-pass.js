/**
 * The render pass of docs/languages.md, run in the page by `overnightworks-design/testing` and `design.testing`.
 * It returns one finished line per finding, each with its place; the wrappers join the lines into one error.
 * The function carries everything it needs, because the wrappers send its source text to the page.
 *
 * @param {{
 *   language: string,
 *   keys: readonly string[],
 *   root: string | null,
 *   allowOverflow: readonly string[]
 * }} options `root` is a selector for the one region to check, or null for the whole page. `allowOverflow` lists the selectors of regions that may overflow.
 * @returns {Promise<string[]>}
 */
export default async function renderPass(options) {
	const { language, keys, root, allowOverflow } = options;
	await document.fonts.ready;
	const regions = [...document.querySelectorAll(root ?? ':root')];
	if (regions.length !== 1) {
		throw new Error(`The render pass root ${root} matches ${regions.length} elements, and must match exactly one.`);
	}
	const [region] = regions;
	const keySet = new Set(keys);
	const findings = [];
	const place = (/** @type {Element} */ element) => `${element.localName}${element.id.replace(/^(?=.)/, '#')}${[...element.classList].map((name) => '.' + name).join('')}`;
	// A key's token is bounded by any character a sentence puts around a word, and by periods at either end.
	const keysIn = (/** @type {string} */ text) => [
		...new Set([...text.matchAll(/[\p{L}\p{N}_-]+(?:\.+[\p{L}\p{N}_-]+)*/gu)].map(([token]) => token).filter((token) => keySet.has(token)))
	];
	const textProblems = [{ name: '[object Object]', pattern: /\[object Object\]/ }, { name: 'function source', pattern: /=>|\bfunction\s*\(/ }];
	const textAttributes = new Set(['aria-label', 'title', 'placeholder', 'alt']);
	const buttonInputs = 'input[type=submit i], input[type=button i], input[type=reset i]';
	// Chromium reports every option of a closed select as not visible, yet the selected one is the select's label.
	const isRendered = (/** @type {Element | null | undefined} */ element) => element?.checkVisibility({ visibilityProperty: true });
	const showsText = (/** @type {Element} */ element) =>
		isRendered(element) || (element instanceof HTMLOptionElement && element.selected && isRendered(element.closest('select')));
	const actualLanguage = region.getAttribute('lang');
	if (actualLanguage !== language) {
		findings.push(`lang is ${JSON.stringify(actualLanguage)}, expected "${language}": ${place(region)}`);
	}
	const allElements = [region, ...region.querySelectorAll('*')];
	const elements = allElements.filter(isRendered);
	for (const element of allElements.filter(showsText)) {
		for (const { data } of [...element.childNodes].filter((node) => node instanceof Text)) {
			findings.push(
				...keysIn(data).map((key) => `catalog key ${key}: ${place(element)}`),
				...textProblems.filter(({ pattern }) => pattern.test(data)).map(({ name }) => `${name}: ${place(element)}`)
			);
		}
		const isTextAttribute = (/** @type {Attr} */ { name }) => textAttributes.has(name) || (name === 'value' && element.matches(buttonInputs));
		for (const { name, value } of isRendered(element) ? [...element.attributes].filter(isTextAttribute) : []) {
			findings.push(...keysIn(value).map((key) => `catalog key ${key} in ${name}: ${place(element)}`));
		}
	}
	// Firefox sizes the rows of a collapsed-border table half a border narrower than their content: they are measured against the table, a cell is not.
	const fittingWidth = (/** @type {Element} */ element) => {
		const table = element.matches('tr, thead, tbody, tfoot') ? element.closest('table') : null;
		return table && getComputedStyle(table).borderCollapse === 'collapse' ? Math.max(element.clientWidth, table.offsetWidth) : element.clientWidth;
	};
	// A region that clips its own overflow hides what lies past its edge, which is a finding only where a word of it is cut.
	const cutsText = (/** @type {Element} */ element) => {
		const start = element.getBoundingClientRect().left + element.clientLeft;
		const end = start + element.clientWidth;
		const words = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
		for (let node = words.nextNode(); node; node = words.nextNode()) {
			const range = document.createRange();
			range.selectNodeContents(node);
			if (node.textContent?.trim() && isRendered(node.parentElement) && [...range.getClientRects()].some(({ left, right }) => left < start - 0.5 || right > end + 0.5)) {
				return true;
			}
		}
		return false;
	};
	const overflowing = elements
		.filter((element) => element !== document.documentElement && element.clientWidth > 1 && element.scrollWidth > fittingWidth(element))
		.filter((element) => !['auto', 'scroll'].includes(getComputedStyle(element).overflowX) && getComputedStyle(element).textOverflow !== 'ellipsis')
		.filter((element) => !['hidden', 'clip'].includes(getComputedStyle(element).overflowX) || cutsText(element));
	// An element holds the overflow of its descendants, so only the innermost one names the cause, and an allowed region holds its own.
	const innermost = overflowing.filter((outer) => ![...outer.querySelectorAll('*')].some((inner) => overflowing.includes(inner)));
	for (const element of innermost.filter((cause) => !allowOverflow.some((selector) => cause.closest(selector)))) {
		findings.push(`scroll width ${element.scrollWidth} above client width ${element.clientWidth}: ${place(element)}`);
	}
	const page = document.documentElement;
	if (page.scrollWidth > page.clientWidth) {
		findings.push(`the page scrolls sideways, scroll width ${page.scrollWidth} above client width ${page.clientWidth}`);
	}
	return findings;
}
