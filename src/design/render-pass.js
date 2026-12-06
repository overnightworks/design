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

	const regions = root === null ? [document.documentElement] : [...document.querySelectorAll(root)];
	if (regions.length !== 1) {
		throw new Error(`The render pass root ${root} matches ${regions.length} elements, and must match exactly one.`);
	}
	const [region] = regions;
	const keySet = new Set(keys);
	const findings = [];

	const place = (/** @type {Element} */ element) =>
		`${element.localName}${element.id ? `#${element.id}` : ''}${[...element.classList].map((name) => `.${name}`).join('')}`;
	const isSeen = (/** @type {Element} */ element) =>
		element.getClientRects().length > 0 && getComputedStyle(element).visibility !== 'hidden';
	// A key ends its token at any character a sentence puts around a word, and at a sentence period.
	const keysIn = (/** @type {string} */ text) => [
		...new Set(
			[...text.matchAll(/[\p{L}\p{N}_.-]+/gu)].map(([token]) => token.replace(/\.+$/, '')).filter((token) => keySet.has(token))
		)
	];

	const actualLanguage = region.getAttribute('lang');
	if (actualLanguage !== language) {
		const shown = actualLanguage === null ? 'missing' : `"${actualLanguage}"`;
		findings.push(`lang is ${shown}, expected "${language}": ${place(region)}`);
	}

	const elements = [region, ...region.querySelectorAll('*')].filter(isSeen);
	for (const element of elements) {
		for (const node of element.childNodes) {
			if (node instanceof Text) {
				for (const key of keysIn(node.data)) findings.push(`catalog key ${key}: ${place(element)}`);
				if (node.data.includes('[object Object]')) findings.push(`[object Object]: ${place(element)}`);
				if (/=>|\bfunction\s*\(/.test(node.data)) findings.push(`function source: ${place(element)}`);
			}
		}
		for (const attribute of ['aria-label', 'title', 'placeholder', 'alt']) {
			for (const key of keysIn(element.getAttribute(attribute) ?? '')) {
				findings.push(`catalog key ${key} in ${attribute}: ${place(element)}`);
			}
		}
	}

	const scrollsByDesign = (/** @type {Element} */ element) => {
		const { overflowX, textOverflow } = getComputedStyle(element);
		return ['auto', 'scroll'].includes(overflowX) || textOverflow === 'ellipsis';
	};
	const allowed = (/** @type {Element} */ element) => allowOverflow.some((selector) => element.closest(selector) !== null);
	const overflowing = elements.filter(
		(element) =>
			element !== document.documentElement &&
			element.clientWidth > 1 &&
			element.scrollWidth > element.clientWidth &&
			!scrollsByDesign(element) &&
			!allowed(element)
	);
	// An element holds the overflow of its descendants, so only the innermost one names the cause.
	for (const element of overflowing.filter((outer) => overflowing.every((inner) => inner === outer || !outer.contains(inner)))) {
		findings.push(`scroll width ${element.scrollWidth} above client width ${element.clientWidth}: ${place(element)}`);
	}

	const page = document.documentElement;
	if (page.scrollWidth > page.clientWidth) {
		findings.push(`the page scrolls sideways, scroll width ${page.scrollWidth} above client width ${page.clientWidth}`);
	}
	return findings;
}
