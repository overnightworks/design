import { createRawSnippet, mount, tick } from 'svelte';
import { SvelteMap } from 'svelte/reactivity';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import HelperChat from './HelperChat.svelte';
import { mountInDocument } from '../support/mountInDocument.ts';
import type { HelperChatProps, HelperMessage, HelperPick } from './types.ts';
import { loadWords } from './words/index.ts';

const en = await loadWords('en');
const de = await loadWords('de');

const text = (content: string) => createRawSnippet(() => ({ render: () => `<span>${content}</span>` }));

function baseProps(overrides: Partial<HelperChatProps<HelperMessage>> = {}): HelperChatProps<HelperMessage> {
	return {
		messages: [],
		running: false,
		history: { state: 'ready' },
		helperName: 'Mozart',
		emptyHint: 'Ask me anything',
		placeholder: 'Ask for a rewrite…',
		draft: '',
		onDraft: () => {},
		onSend: () => {},
		words: en,
		...overrides
	};
}

function render(overrides: Partial<HelperChatProps<HelperMessage>> = {}): Promise<HTMLElement> {
	return mountInDocument((into) => mount(HelperChat, { target: into, props: baseProps(overrides) }));
}

const field = (root: HTMLElement) => root.querySelector('textarea')!;
const status = (root: HTMLElement) => root.querySelector('[role="status"]');
const visibleLine = (root: HTMLElement) => root.querySelector('ol [aria-hidden="true"]');

// The bubble, the AI mark and the tool row have no role: the bubble is the item's content after its speaker, the mark the element worded with the kit's AI mark word, the tool row the parent of the kit's tool word.
const bubbleOf = (item: Element) => (item.lastElementChild === item.firstElementChild ? null : item.lastElementChild);
const bubbles = (root: HTMLElement) => [...root.querySelectorAll('li')].map(bubbleOf).filter((bubble) => bubble !== null);
const aiMarks = (scope: Element) => [...scope.querySelectorAll('span')].filter((candidate) => candidate.textContent === en['aiMark.label'] && candidate.children.length === 0);
const toolRow = (root: HTMLElement, tool: string) =>
	[...root.querySelectorAll('span')].find((candidate) => candidate.textContent === en['helperChat.ranTool']({ tool }))!.parentElement!;

// jsdom has no layout, so a resize is reported by hand.
const resizeReports: ResizeObserverCallback[] = [];

beforeEach(() => {
	vi.stubGlobal(
		'ResizeObserver',
		class {
			constructor(report: ResizeObserverCallback) {
				resizeReports.push(report);
			}
			observe(): void {}
			disconnect(): void {}
		}
	);
});

afterEach(() => {
	vi.unstubAllGlobals();
	resizeReports.length = 0;
});

function press(target: HTMLElement, init: KeyboardEventInit): KeyboardEvent {
	const event = new KeyboardEvent('keydown', { bubbles: true, cancelable: true, ...init });
	target.dispatchEvent(event);
	return event;
}

describe('the message list', () => {
	it('shows the empty hint while there is no message and no hint once there is one', async () => {
		const empty = await render();
		expect(empty.textContent).toContain('Ask me anything');
		const filled = await render({ messages: [{ role: 'user', text: 'Hello' }] });
		expect(filled.textContent).not.toContain('Ask me anything');
	});

	it('names the message list with the kit word and the helper’s name and makes each message one of its items', async () => {
		const root = await render({ messages: [{ role: 'user', text: 'Hi' }, { role: 'assistant', text: 'Hello' }], words: de });
		const lists = root.querySelectorAll('[role="list"]');
		expect(lists).toHaveLength(1);
		expect(lists[0].getAttribute('aria-label')).toBe(de['helperChat.listLabel']({ name: 'Mozart' }));
		expect([...lists[0].children].map((item) => item.tagName)).toEqual(['LI', 'LI']);
		expect(lists[0].closest('[aria-live]')).toBeNull();
	});

	it('shows only the empty hint, no list, while there is no message', async () => {
		const root = await render();
		expect(root.querySelector('[role="list"], ol, li')).toBeNull();
		expect(root.textContent).toContain('Ask me anything');
	});

	it('shows no bubble for a helper message with neither text nor tool calls', async () => {
		const root = await render({ messages: [{ role: 'user', text: 'Hi' }, { role: 'assistant', text: '' }] });
		expect(bubbles(root)).toHaveLength(1);
	});

	it('gives a tool row no title without a title function and no target without a target snippet', async () => {
		const root = await render({
			messages: [{ role: 'assistant', text: 'Done', toolCalls: [{ name: 'rewrite', input: {} }] }]
		});
		const row = toolRow(root, 'rewrite');
		expect(row.hasAttribute('title')).toBe(false);
		expect(row.children).toHaveLength(1);
	});

	it('shows the app’s problem line after the message it belongs to, called with that message and index', async () => {
		const root = await render({
			messages: [
				{ role: 'user', text: 'Hi' },
				{ role: 'assistant', text: 'Oops' }
			],
			problemLine: createRawSnippet((parameters) => ({
				render: () => `<p class="problem">${parameters().message.role}@${parameters().index}</p>`
			}))
		});
		const messages = [...root.querySelectorAll('li')];
		expect(messages.map((message) => message.querySelector('.problem')?.textContent)).toEqual(['user@0', 'assistant@1']);
	});

	it('hands the app’s own message type to its snippets', async () => {
		type AppMessage = HelperMessage & { readonly id: string };
		const props: HelperChatProps<AppMessage> = {
			...baseProps(),
			messages: [{ role: 'assistant', text: 'Hi', id: 'm-7' }],
			problemLine: createRawSnippet((parameters) => ({ render: () => `<p class="problem">${parameters().message.id}</p>` }))
		};
		const target = await mountInDocument((into) => mount(HelperChat<AppMessage>, { target: into, props }));
		expect(target.querySelector('.problem')?.textContent).toBe('m-7');
	});
});

describe('the message list while it is resized', () => {
	async function renderScrolledTo(scrollTop: number): Promise<HTMLElement> {
		const root = await render({ messages: [{ role: 'user', text: 'Hi' }] });
		const region = root.querySelector<HTMLElement>('[role="region"]')!;
		let top = scrollTop;
		Object.defineProperties(region, {
			scrollHeight: { value: 500 },
			clientHeight: { value: 200 },
			scrollTop: { get: () => top, set: (next: number) => (top = next) }
		});
		region.dispatchEvent(new Event('scroll'));
		return region;
	}

	it('keeps its place when its box is resized while scrolled up', async () => {
		const region = await renderScrolledTo(100);
		for (const report of resizeReports) report([], {} as ResizeObserver);
		expect(region.scrollTop).toBe(100);
	});
});

describe('the history', () => {
	it('shows the failure as an alert instead of the list when it failed', async () => {
		const root = await render({ history: { state: 'failed', failure: 'Chat is gone' }, messages: [{ role: 'user', text: 'Hi' }] });
		expect(root.querySelector('[role="alert"]')?.textContent).toBe('Chat is gone');
		expect(root.querySelector('ol')).toBeNull();
		expect(root.textContent).not.toContain('Hi');
	});
});

describe('the thinking line', () => {
	it.each([
		['the last message is the person’s', [{ role: 'user', text: 'Hi' }] as HelperMessage[], true],
		['the last helper message already has text', [{ role: 'assistant', text: 'Here' }] as HelperMessage[], true],
		['no turn runs', [{ role: 'assistant', text: '' }] as HelperMessage[], false]
	])('is empty when %s', async (_case, messages, running) => {
		const root = await render({ messages, running });
		expect(status(root)?.textContent).toBe('');
	});

	it('shows the visible thinking line, hidden from assistive technology, after the tool rows in the last helper bubble', async () => {
		const root = await render({
			messages: [{ role: 'assistant', text: '', toolCalls: [{ name: 'rewrite', input: {} }] }],
			running: true
		});
		const row = toolRow(root, 'rewrite');
		const visible = visibleLine(root)!;
		expect(bubbles(root)[0].contains(visible)).toBe(true);
		expect(visible.getAttribute('aria-hidden')).toBe('true');
		expect(visible.textContent).toBe(en['helperChat.thinking']({ name: 'Mozart' }));
		expect(row.compareDocumentPosition(visible)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
	});

	it('gives the pending helper message one AiMark and its bubble the visible thinking line while it has neither text nor tool calls', async () => {
		const root = await render({ messages: [{ role: 'user', text: 'Hi' }, { role: 'assistant', text: '' }], running: true });
		const shown = bubbles(root);
		expect(shown).toHaveLength(2);
		expect(aiMarks(shown[1])).toHaveLength(1);
		expect(shown[1].contains(visibleLine(root))).toBe(true);
	});

	it('keeps the status element out of the list, as a direct child of the part’s root', async () => {
		const root = await render({ messages: [{ role: 'user', text: 'Hi' }, { role: 'assistant', text: '' }], running: true });
		expect(status(root)!.parentElement).toBe(root.firstElementChild);
	});

	it.each([
		['starts', false, true],
		['stops', true, false]
	])('keeps the one status element and shows the visible line only while thinking when a turn %s on an unchanged empty helper message', async (_case, before, after) => {
		const held = new SvelteMap<string, boolean>([['running', before]]);
		const props = Object.defineProperties(baseProps({ messages: [{ role: 'user', text: 'Hi' }, { role: 'assistant', text: '' }] }), {
			running: { enumerable: true, get: () => held.get('running')! }
		});
		const target = await mountInDocument((into) => mount(HelperChat, { target: into, props }));
		const line = status(target)!;
		expect(visibleLine(target) !== null).toBe(before);

		held.set('running', after);
		await tick();
		expect(status(target)).toBe(line);
		expect(target.querySelectorAll('[role="status"]')).toHaveLength(1);
		expect(visibleLine(target) !== null).toBe(after);
		expect(line.textContent === '').toBe(!after);
	});

	it('keeps the one status element while the history changes, with its text empty unless the list shows, and while the list is replaced', async () => {
		const held = new SvelteMap<string, unknown>([
			['history', { state: 'ready' }],
			['messages', [{ role: 'user', text: 'Hi' }, { role: 'assistant', text: '' }]]
		]);
		const props = Object.defineProperties(baseProps({ running: true }), {
			history: { enumerable: true, get: () => held.get('history') as HelperChatProps<HelperMessage>['history'] },
			messages: { enumerable: true, get: () => held.get('messages') as HelperMessage[] }
		});
		const target = await mountInDocument((into) => mount(HelperChat, { target: into, props }));
		const line = status(target)!;
		expect(line.textContent).toBe(en['helperChat.thinking']({ name: 'Mozart' }));

		for (const state of [{ state: 'loading' }, { state: 'failed', failure: 'Gone' }, { state: 'ready' }]) {
			held.set('history', state);
			await tick();
			expect(status(target)).toBe(line);
			expect(target.querySelectorAll('[role="status"]')).toHaveLength(1);
			expect(line.textContent === '').toBe(state.state !== 'ready');
			expect(visibleLine(target) !== null).toBe(state.state === 'ready');
		}

		held.set('messages', [{ role: 'user', text: 'Earlier' }, { role: 'assistant', text: 'Answer' }, { role: 'user', text: 'Hi' }, { role: 'assistant', text: '' }]);
		await tick();
		expect(status(target)).toBe(line);
		expect(line.textContent).toBe(en['helperChat.thinking']({ name: 'Mozart' }));
		expect(bubbles(target)[3].contains(visibleLine(target))).toBe(true);
	});
});

describe('the composer', () => {
	it('names the field by the kit word with the helper’s name and shows the app’s placeholder', async () => {
		const root = await render();
		expect(field(root).getAttribute('aria-label')).toBe(en['helperChat.composerLabel']({ name: 'Mozart' }));
		expect(field(root).placeholder).toBe('Ask for a rewrite…');
	});

	it('puts the bar of tags between the banner and the composer box', async () => {
		const root = await render({ composerTop: text('Tag bar'), readOnly: text('Archived') });
		const box = field(root).parentElement!;
		const order = [...box.parentElement!.children].map((child) => (child === box ? 'box' : child.textContent));
		expect(order).toEqual(['Archived', 'Tag bar', 'box']);
	});

	it('leaves a press on the field to the browser, which places the caret', async () => {
		const root = await render();
		const down = new MouseEvent('mousedown', { bubbles: true, cancelable: true });
		field(root).dispatchEvent(down);
		expect(down.defaultPrevented).toBe(false);
	});

	it.each([
		['loading', { state: 'loading' }],
		['failed', { state: 'failed', failure: 'Gone' }]
	] as const)('throws nothing when the history goes ready, %s, ready, keeps the newest message in view, keeps the focus in the field and still picks an option', async (_case, between) => {
		const unhandled = vi.fn();
		const onPick = vi.fn();
		const pick = pickOf({ active: undefined, onPick });
		const held = new SvelteMap<string, unknown>([['history', { state: 'ready' }]]);
		const history = () => held.get('history') as HelperChatProps<HelperMessage>['history'];
		const props = Object.defineProperties(baseProps(), {
			history: { enumerable: true, get: history },
			composerPick: { enumerable: true, get: () => (history().state === 'ready' ? pick : undefined) }
		});
		process.on('uncaughtException', unhandled);
		try {
			const root = await mountInDocument((into) => mount(HelperChat, { target: into, props }));
			for (const state of [between, { state: 'ready' }]) {
				held.set('history', state);
				await tick();
			}
			await new Promise((resolve) => setTimeout(resolve));
			expect(unhandled).not.toHaveBeenCalled();
			const region = root.querySelector<HTMLElement>('[role="region"]')!;
			let top = 499;
			Object.defineProperties(region, {
				scrollHeight: { value: 500 },
				scrollTop: { get: () => top, set: (next: number) => (top = next) }
			});
			resizeReports.at(-1)!([], {} as ResizeObserver);
			expect(region.scrollTop).toBe(500);
			const down = new MouseEvent('mousedown', { bubbles: true, cancelable: true });
			field(root).parentElement!.dispatchEvent(down);
			expect(down.defaultPrevented).toBe(true);
			optionNamed(root, 'Clara Wieck').click();
			expect(onPick).toHaveBeenCalledWith('clara');
		} finally {
			process.off('uncaughtException', unhandled);
		}
	});
});

describe('sending', () => {
	it.each<[string, Partial<HelperChatProps<HelperMessage>>]>([
		['a turn runs', { draft: 'Hello', running: true }],
		['the draft is empty', { draft: '' }],
		['the draft is only white space', { draft: ' \n ' }],
		['the chat is read-only', { draft: 'Hello', readOnly: text('Archived') }]
	])('sends nothing and still cancels a plain Enter when %s', async (_case, overrides) => {
		const onSend = vi.fn();
		const root = await render({ onSend, ...overrides });
		const event = press(field(root), { key: 'Enter' });
		expect(onSend).not.toHaveBeenCalled();
		expect(event.defaultPrevented).toBe(true);
	});

	it('sends nothing and still cancels a plain Enter while an IME composes', async () => {
		const onSend = vi.fn();
		const root = await render({ draft: 'こんにち', onSend });
		const event = press(field(root), { key: 'Enter', isComposing: true });
		expect(onSend).not.toHaveBeenCalled();
		expect(event.defaultPrevented).toBe(true);
	});
});

describe('read-only', () => {
	it('shows no banner and enables the field without the snippet', async () => {
		const root = await render();
		expect(field(root).parentElement!.parentElement!.textContent?.trim()).toBe(en['helperChat.send']);
		expect(field(root).disabled).toBe(false);
	});
});

const titles: Record<string, string> = { anna: 'Anna Schmidt', bach: 'J. S. Bach', clara: 'Clara Wieck' };
const titleSnippet = createRawSnippet((key: () => string) => ({ render: () => `<span>${titles[key()]}</span>` }));

function pickOf(overrides: Partial<HelperPick> = {}): HelperPick {
	return {
		label: 'People',
		open: true,
		keys: ['anna', 'bach', 'clara'],
		active: 'anna',
		option: titleSnippet,
		empty: 'No one matches',
		onPick: () => {},
		onDismiss: () => {},
		...overrides
	};
}

/** Mounts the part with a pick list the test can replace afterwards. */
async function renderWithPick(pick: HelperPick, overrides: Partial<HelperChatProps<HelperMessage>> = {}) {
	const held = new SvelteMap<string, HelperPick>([['pick', pick]]);
	const props = Object.defineProperties(baseProps(overrides), { composerPick: { enumerable: true, get: () => held.get('pick') } });
	const root = await mountInDocument((into) => mount(HelperChat, { target: into, props }));
	return {
		root,
		async change(changes: Partial<HelperPick>): Promise<void> {
			held.set('pick', { ...held.get('pick')!, ...changes });
			await tick();
		}
	};
}

const listbox = (root: HTMLElement) => root.querySelector<HTMLElement>('[role="listbox"]');
const options = (root: HTMLElement) => [...root.querySelectorAll<HTMLElement>('[role="option"]')];
const optionNamed = (root: HTMLElement, title: string) => options(root).find((option) => option.textContent?.trim() === title)!;
const pickAttributes = ['aria-autocomplete', 'aria-haspopup', 'aria-controls', 'aria-activedescendant'];

describe('the pick list', () => {
	const scrolled: { element: Element; options: ScrollIntoViewOptions | undefined }[] = [];

	beforeEach(() => {
		Object.defineProperty(Element.prototype, 'scrollIntoView', {
			configurable: true,
			value(this: Element, options?: ScrollIntoViewOptions) {
				scrolled.push({ element: this, options });
			}
		});
	});

	afterEach(() => {
		scrolled.length = 0;
		Reflect.deleteProperty(Element.prototype, 'scrollIntoView');
	});

	it.each<[string, Partial<HelperPick>]>([
		['no key is active', { active: undefined }],
		['the active key is not among the keys', { active: 'zorro' }],
		['the list is closed', { open: false }]
	])('gives the field no active descendant while %s', async (_case, overrides) => {
		const { root } = await renderWithPick(pickOf(overrides));
		expect(field(root).hasAttribute('aria-activedescendant')).toBe(false);
	});

	it('scrolls the active option into view when the active key or the candidates change and when the list opens', async () => {
		const { root, change } = await renderWithPick(pickOf({ open: false }));
		expect(scrolled).toEqual([]);
		await change({ open: true });
		expect(scrolled.map(({ element }) => element)).toEqual([optionNamed(root, 'Anna Schmidt')]);
		await change({ active: 'clara' });
		await change({ keys: ['bach', 'clara'] });
		expect(scrolled.map(({ element }) => element.textContent?.trim())).toEqual(['Anna Schmidt', 'Clara Wieck', 'Clara Wieck']);
		expect(scrolled.every(({ options }) => options?.block === 'nearest')).toBe(true);
	});

	it('offers no list and no pick attributes while the field is read-only', async () => {
		const root = await render({ composerPick: pickOf(), readOnly: text('Archived') });
		expect(listbox(root)).toBeNull();
		expect(pickAttributes.map((name) => field(root).hasAttribute(name))).toEqual([false, false, false, false]);
		expect(root.querySelectorAll('[role="status"]')).toHaveLength(1);
	});

	describe('Escape and blur', () => {
		it.each<[string, KeyboardEventInit, Partial<HelperPick>]>([
			['an IME composes', { key: 'Escape', isComposing: true }, {}],
			['the list is closed', { key: 'Escape' }, { open: false }],
			['another key is pressed', { key: 'ArrowDown' }, {}]
		])('asks nothing when %s', async (_case, keyInit, pickOverrides) => {
			const onDismiss = vi.fn();
			const root = await render({ composerPick: pickOf({ onDismiss, ...pickOverrides }) });
			const event = press(field(root), keyInit);
			expect(onDismiss).not.toHaveBeenCalled();
			expect(event.defaultPrevented).toBe(false);
		});

		it('cancels the default of an Escape that closes the open list and asks the app to close it once', async () => {
			const onDismiss = vi.fn();
			const root = await render({ composerPick: pickOf({ onDismiss }) });
			const event = press(field(root), { key: 'Escape' });
			expect(onDismiss).toHaveBeenCalledTimes(1);
			expect(event.defaultPrevented).toBe(true);
		});

		it('asks nothing when the field loses focus while the list is closed', async () => {
			const onDismiss = vi.fn();
			const root = await render({ composerPick: pickOf({ onDismiss, open: false }) });
			field(root).focus();
			field(root).blur();
			expect(onDismiss).not.toHaveBeenCalled();
		});
	});
});
