/**
 * Browser-side render-pass evaluator shared by `overnightworks-design/testing` and Python `design.testing`.
 * Kept self-contained (no imports or outer closures) so Playwright can serialize and execute it in any page.
 *
 * @param {{
 *   language: string;
 *   catalogKeys: readonly string[];
 *   allowOverflowSelectors?: readonly string[];
 * }} options
 * @returns {string[]}
 */
export function evaluateRenderPass({ language, catalogKeys, allowOverflowSelectors = [] }) {
	const findings = [];
	const root = document.documentElement;
	const actualLang = root.getAttribute('lang');
	if (actualLang !== language) findings.push(`lang: expected "${language}", got "${actualLang ?? ''}"`);
	const allowed = (el) => allowOverflowSelectors.some((sel) => el.closest(sel) !== null);
	const describe = (el) => [el.localName, ...el.classList].join('.');
	const attrs = ['aria-label', 'title', 'placeholder', 'alt'];
	const readDirectText = (el) =>
		[...el.childNodes].filter((node) => node.nodeType === 3).map((node) => /** @type {Text} */ (node).data).join(' ').trim();
	const keySet = new Set(catalogKeys);
	const seenKeys = new Set();
	const seenBoxes = new Set();
	const checkText = (el, text) => {
		for (const raw of text.split(/[^A-Za-z0-9._-]+/)) {
			let start = 0;
			let end = raw.length;
			while (start < end && raw[start] === '.') start += 1;
			while (end > start && raw[end - 1] === '.') end -= 1;
			const token = raw.slice(start, end);
			if (keySet.has(token) && !seenKeys.has(token)) {
				seenKeys.add(token);
				findings.push(`catalog key: ${token} in ${describe(el)}`);
			}
		}
		if (text.includes('[object Object]')) findings.push(`unrendered object: [object Object] in ${describe(el)}`);
		if (/=>|\bfunction\s*\(/.test(text)) findings.push(`function source: ${describe(el)}`);
	};
	const checkOverflow = (el) => {
		let box = el;
		while (box !== root && box.clientWidth === 0) box = /** @type {HTMLElement} */ (box.parentElement);
		if (box === root || box.clientWidth <= 1) return;
		const { overflowX, textOverflow } = getComputedStyle(box);
		const skips = ['auto', 'scroll'].includes(overflowX) || textOverflow === 'ellipsis';
		if (!skips && box.scrollWidth > box.clientWidth + 1 && !seenBoxes.has(box)) {
			seenBoxes.add(box);
			findings.push(`overflow: ${describe(box)} ${box.scrollWidth} > ${box.clientWidth}`);
		}
	};
	if (root.clientWidth > 0 && root.scrollWidth > root.clientWidth + 1 && !allowed(root)) {
		findings.push(`overflow: page ${root.scrollWidth} > ${root.clientWidth}`);
	}
	for (const el of [document.body, ...document.body.querySelectorAll('*')]) {
		if (el.getClientRects().length === 0 || getComputedStyle(el).visibility === 'hidden') continue;
		const directText = readDirectText(el);
		const attrText = attrs.map((name) => el.getAttribute(name) ?? '').join(' ').trim();
		const text = `${directText} ${attrText}`.trim();
		if (text) checkText(el, text);
		if (directText && !allowed(el)) checkOverflow(el);
	}
	return findings;
}
