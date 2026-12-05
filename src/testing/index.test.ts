import { mount } from 'svelte';
import { afterEach, describe, expect, it } from 'vitest';
import AiMark from '../lib/AiMark.svelte';
import {
	RENDER_PASS_VIEWPORTS,
	assertRenderPass,
	assertThemePerPerson,
	furtherLanguages,
	mountInDocument,
	unmountMounted,
	watchPageErrors,
	type ConsoleMessageLike,
	type PersistedThemeChoice,
	type RenderPassPage,
	type ThemePerPersonPage,
	type ThemeResponseLike,
	type ThemeRouteLike
} from './index.ts';

afterEach(async () => {
	await unmountMounted();
	document.documentElement.removeAttribute('lang');
	delete document.documentElement.dataset.theme;
	document.body.innerHTML = '';
	localStorage.clear();
});

function setGeometry(element: Element, { clientWidth, scrollWidth, visible = true }: { clientWidth: number; scrollWidth: number; visible?: boolean }): void {
	Object.defineProperty(element, 'clientWidth', { configurable: true, value: clientWidth });
	Object.defineProperty(element, 'scrollWidth', { configurable: true, value: scrollWidth });
	Object.defineProperty(element, 'getClientRects', {
		configurable: true,
		value: () => (visible ? [{ width: clientWidth, height: 20 }] : [])
	});
}

function createDomPage(): {
	page: RenderPassPage;
	emitConsole: (type: string, text: string) => void;
	emitPageError: (message: string) => void;
} {
	const consoleListeners: ((message: ConsoleMessageLike) => void)[] = [];
	const pageErrorListeners: ((error: Error) => void)[] = [];
	const page: RenderPassPage = {
		evaluate: async (fn, arg) => fn(arg),
		on(event: 'console' | 'pageerror', listener: ((message: ConsoleMessageLike) => void) | ((error: Error) => void)) {
			if (event === 'console') consoleListeners.push(listener as (message: ConsoleMessageLike) => void);
			else pageErrorListeners.push(listener as (error: Error) => void);
		}
	};
	return {
		page,
		emitConsole: (type, text) => {
			for (const listener of consoleListeners) listener({ type: () => type, text: () => text });
		},
		emitPageError: (message) => {
			for (const listener of pageErrorListeners) listener(new Error(message));
		}
	};
}

describe('furtherLanguages and RENDER_PASS_VIEWPORTS', () => {
	it('returns offered languages beyond the source language in order', () => {
		expect(furtherLanguages(['de', 'en', 'fr'] as const, 'de')).toEqual(['en', 'fr']);
		expect(furtherLanguages(['en'] as const, 'en')).toEqual([]);
	});

	it('defines the canonical mobile and desktop render-pass viewports', () => {
		expect(RENDER_PASS_VIEWPORTS).toEqual({
			mobile: { width: 390, height: 844 },
			desktop: { width: 1280, height: 800 }
		});
	});
});

describe('mountInDocument and unmountMounted', () => {
	it('mounts into a fresh element and removes it on unmountMounted', async () => {
		const target = await mountInDocument((into) => mount(AiMark, { target: into }));
		expect(document.body.contains(target)).toBe(true);
		expect(target.textContent).toBe('AI');

		await unmountMounted();
		expect(document.body.contains(target)).toBe(false);
		await unmountMounted();
	});

	it('mounts into a supplied place without creating a wrapper', async () => {
		const place = document.createElement('section');
		document.body.append(place);
		const target = await mountInDocument((into) => mount(AiMark, { target: into }), place);
		expect(target).toBe(place);
		expect(place.textContent).toBe('AI');

		await unmountMounted();
		expect(document.body.contains(place)).toBe(false);
	});
});

describe('assertRenderPass and watchPageErrors', () => {
	it('passes on a clean page and ignores hidden, sr-only, scrolling, ellipsis, and allowed elements', async () => {
		document.documentElement.setAttribute('lang', 'en');
		setGeometry(document.documentElement, { clientWidth: 390, scrollWidth: 390 });
		setGeometry(document.body, { clientWidth: 390, scrollWidth: 390 });

		document.body.innerHTML = `
			<div class="empty"></div>
			<p class="clean" title="Clean title">Welcome home</p>
			<input aria-label="Search field" placeholder="Type here" />
			<span class="hidden-rect">signIn.logIn</span>
			<span class="hidden-vis" style="visibility: hidden">signIn.logIn</span>
			<span class="sr-only">Screen reader label</span>
			<div class="scroll-auto" style="overflow-x: auto">Wide scrolling text</div>
			<div class="scroll-box" style="overflow-x: scroll">Wide scroll box</div>
			<div class="clip" style="text-overflow: ellipsis">Truncated label</div>
			<div class="allowed-el">Intentionally wide</div>
			<div class="allowed-box"><span class="inline-in-allowed">Inline wide</span></div>
			<div class="zero-wrap"><span class="zero-inline">Zero box inline</span></div>
		`;
		setGeometry(document.querySelector('.empty')!, { clientWidth: 100, scrollWidth: 100 });
		setGeometry(document.querySelector('.clean')!, { clientWidth: 200, scrollWidth: 200 });
		setGeometry(document.querySelector('input')!, { clientWidth: 200, scrollWidth: 200 });
		setGeometry(document.querySelector('.hidden-rect')!, { clientWidth: 100, scrollWidth: 300, visible: false });
		setGeometry(document.querySelector('.hidden-vis')!, { clientWidth: 100, scrollWidth: 300 });
		setGeometry(document.querySelector('.sr-only')!, { clientWidth: 1, scrollWidth: 200 });
		setGeometry(document.querySelector('.scroll-auto')!, { clientWidth: 100, scrollWidth: 250 });
		setGeometry(document.querySelector('.scroll-box')!, { clientWidth: 100, scrollWidth: 250 });
		setGeometry(document.querySelector('.clip')!, { clientWidth: 100, scrollWidth: 250 });
		setGeometry(document.querySelector('.allowed-el')!, { clientWidth: 100, scrollWidth: 250 });
		setGeometry(document.querySelector('.allowed-box')!, { clientWidth: 100, scrollWidth: 250 });
		setGeometry(document.querySelector('.inline-in-allowed')!, { clientWidth: 0, scrollWidth: 0 });
		setGeometry(document.querySelector('.zero-wrap')!, { clientWidth: 0, scrollWidth: 0 });
		setGeometry(document.querySelector('.zero-inline')!, { clientWidth: 0, scrollWidth: 0 });
		// Body width 0 for the zero-wrap chain to reach documentElement safely.
		setGeometry(document.body, { clientWidth: 0, scrollWidth: 0 });

		const { page } = createDomPage();
		await expect(
			assertRenderPass(page, {
				language: 'en',
				catalogKeys: ['signIn.logIn', 'ok'],
				allowOverflowSelectors: ['.allowed-el', '.allowed-box']
			})
		).resolves.toBeUndefined();
	});

	it('allows page-level overflow when html matches allowOverflowSelectors and handles zero-width root', async () => {
		document.documentElement.setAttribute('lang', 'de');
		setGeometry(document.documentElement, { clientWidth: 390, scrollWidth: 450 });
		setGeometry(document.body, { clientWidth: 390, scrollWidth: 390, visible: false });

		const { page } = createDomPage();
		await expect(
			assertRenderPass(page, {
				language: 'de',
				catalogKeys: [],
				allowOverflowSelectors: ['html']
			})
		).resolves.toBeUndefined();

		setGeometry(document.documentElement, { clientWidth: 0, scrollWidth: 450 });
		await expect(assertRenderPass(page, { language: 'de', catalogKeys: [] })).resolves.toBeUndefined();
	});

	it('reports missing or wrong lang, leaked keys, unrendered objects, function source, and overflow', async () => {
		setGeometry(document.documentElement, { clientWidth: 390, scrollWidth: 420 });
		setGeometry(document.body, { clientWidth: 390, scrollWidth: 390 });

		document.body.innerHTML = `
			<p class="keys">Leaked .signIn.logIn and signIn.logIn. again</p>
			<button aria-label="account.logOut">Button</button>
			<p class="obj">Hello [object Object]</p>
			<p class="arrow">({ name }) => name</p>
			<p class="fn">function (x) { return x; }</p>
			<div class="wide"><span class="a">First</span><span class="b">Second</span></div>
		`;
		for (const selector of ['.keys', 'button', '.obj', '.arrow', '.fn']) {
			setGeometry(document.querySelector(selector)!, { clientWidth: 200, scrollWidth: 200 });
		}
		setGeometry(document.querySelector('.wide')!, { clientWidth: 100, scrollWidth: 180 });
		setGeometry(document.querySelector('.a')!, { clientWidth: 0, scrollWidth: 0 });
		setGeometry(document.querySelector('.b')!, { clientWidth: 0, scrollWidth: 0 });

		const { page } = createDomPage();
		await expect(
			assertRenderPass(page, {
				language: 'en',
				catalogKeys: ['signIn.logIn', 'account.logOut']
			})
		).rejects.toThrow(
			/lang: expected "en", got ""[\s\S]*overflow: page 420 > 390[\s\S]*catalog key: signIn\.logIn[\s\S]*catalog key: account\.logOut[\s\S]*unrendered object: \[object Object\][\s\S]*function source: p\.arrow[\s\S]*function source: p\.fn[\s\S]*overflow: div\.wide 180 > 100/
		);

		document.documentElement.setAttribute('lang', 'de');
		setGeometry(document.documentElement, { clientWidth: 390, scrollWidth: 390 });
		document.body.innerHTML = '';
		await expect(assertRenderPass(page, { language: 'en', catalogKeys: [] })).rejects.toThrow(
			'lang: expected "en", got "de"'
		);
	});

	it('tracks page and console errors, respects allowConsoleStatuses, and drains between assertions', async () => {
		document.documentElement.setAttribute('lang', 'en');
		setGeometry(document.documentElement, { clientWidth: 390, scrollWidth: 390 });
		setGeometry(document.body, { clientWidth: 390, scrollWidth: 390, visible: false });

		const { page, emitConsole, emitPageError } = createDomPage();
		watchPageErrors(page);
		watchPageErrors(page);

		emitConsole('warning', 'ignored warning');
		emitConsole('error', 'Failed to load resource: the server responded with a status of 403 (Forbidden)');
		await assertRenderPass(page, {
			language: 'en',
			catalogKeys: [],
			allowConsoleStatuses: [403]
		});

		emitConsole('error', 'Failed to load resource: the server responded with a status of 500 (Server Error)');
		emitConsole('error', 'Unexpected console failure');
		emitPageError('Uncaught ReferenceError: boom');
		await expect(
			assertRenderPass(page, {
				language: 'en',
				catalogKeys: [],
				allowConsoleStatuses: [403]
			})
		).rejects.toThrow(
			/console: Failed to load resource: the server responded with a status of 500[\s\S]*console: Unexpected console failure[\s\S]*pageerror: Uncaught ReferenceError: boom/
		);

		// Drained after previous assertion: a clean re-check passes.
		await assertRenderPass(page, { language: 'en', catalogKeys: [] });
	});
});

interface FakeThemeHarness {
	page: ThemePerPersonPage;
	unrouted: string[];
	openMenu: (page: ThemePerPersonPage) => Promise<void>;
	selectTheme: (page: ThemePerPersonPage, choice: PersistedThemeChoice) => Promise<void>;
}

interface ThemeHarnessOptions {
	storageKey: string;
	themePath: string;
	saveOk: boolean;
	setDomOnDark: boolean;
	setStorageOnDark: boolean;
	keepOnHeldReload: boolean;
	keepOnFullReload: boolean;
	clearDomOnFollow: boolean;
	followStorageValue: string | null;
}

const DEFAULT_THEME_HARNESS: ThemeHarnessOptions = {
	storageKey: 'app.theme',
	themePath: '/api/settings/theme',
	saveOk: true,
	setDomOnDark: true,
	setStorageOnDark: true,
	keepOnHeldReload: true,
	keepOnFullReload: true,
	clearDomOnFollow: true,
	followStorageValue: 'follow-system'
};

function createResponseBus() {
	const waiters: {
		predicate: (response: ThemeResponseLike) => boolean | Promise<boolean>;
		resolve: (response: ThemeResponseLike) => void;
	}[] = [];
	return {
		waitForResponse: (predicate: (response: ThemeResponseLike) => boolean | Promise<boolean>) =>
			new Promise<ThemeResponseLike>((resolve) => {
				waiters.push({ predicate, resolve });
			}),
		emitResponse: async (url: string, method: string, ok: boolean): Promise<void> => {
			const response: ThemeResponseLike = {
				url: () => url,
				ok: () => ok,
				request: () => ({ method: () => method })
			};
			for (const waiter of waiters) {
				if (await waiter.predicate(response)) waiter.resolve(response);
			}
		}
	};
}

function applyThemeSelection(choice: PersistedThemeChoice, options: ThemeHarnessOptions): void {
	if (choice === 'dark') {
		if (options.setDomOnDark) document.documentElement.dataset.theme = 'dark';
		if (options.setStorageOnDark) localStorage.setItem(options.storageKey, 'dark');
	} else if (choice === 'follow-system') {
		if (options.clearDomOnFollow) delete document.documentElement.dataset.theme;
		if (options.followStorageValue === null) localStorage.removeItem(options.storageKey);
		else localStorage.setItem(options.storageKey, options.followStorageValue);
	}
}

function createThemeHarness(overrides: Partial<ThemeHarnessOptions> = {}): FakeThemeHarness {
	const options: ThemeHarnessOptions = { ...DEFAULT_THEME_HARNESS, ...overrides };
	let heldRoute = false;
	let persisted: PersistedThemeChoice = 'follow-system';
	const unrouted: string[] = [];
	const { waitForResponse, emitResponse } = createResponseBus();

	const page: ThemePerPersonPage = {
		emulateMedia: async () => {},
		evaluate: async (fn, arg) => fn(arg),
		reload: async (reloadOptions) => {
			if (heldRoute && reloadOptions?.waitUntil === 'domcontentloaded') {
				if (!options.keepOnHeldReload) delete document.documentElement.dataset.theme;
				return;
			}
			if (!options.keepOnFullReload || persisted === 'follow-system') {
				delete document.documentElement.dataset.theme;
				return;
			}
			document.documentElement.dataset.theme = persisted;
		},
		waitForResponse,
		route: async (_url, handler) => {
			heldRoute = true;
			void (handler as (route: ThemeRouteLike) => void)({ continue: async () => {} });
		},
		unroute: async (url) => {
			heldRoute = false;
			unrouted.push(url);
		}
	};

	return {
		page,
		unrouted,
		openMenu: async () => {},
		selectTheme: async (_page, choice) => {
			// Emit non-matching noise responses first to exercise the response predicate.
			await emitResponse('/api/other', 'PUT', true);
			await emitResponse(options.themePath, 'GET', true);
			persisted = choice;
			applyThemeSelection(choice, options);
			await emitResponse(options.themePath, 'PUT', options.saveOk);
		}
	};
}

describe('assertThemePerPerson', () => {
	it('passes when theme persists, mirrors pre-paint, reloads, and resets to follow-system', async () => {
		const harness = createThemeHarness();
		await assertThemePerPerson(harness.page, {
			themePath: '/api/settings/theme',
			storageKey: 'app.theme',
			openMenu: harness.openMenu,
			selectTheme: harness.selectTheme
		});
		expect(harness.unrouted).toEqual(['**/api/settings/theme']);
	});

	it('passes when follow-system removes the storage key completely', async () => {
		const harness = createThemeHarness({ followStorageValue: null });
		await expect(
			assertThemePerPerson(harness.page, {
				themePath: '/api/settings/theme',
				storageKey: 'app.theme',
				openMenu: harness.openMenu,
				selectTheme: harness.selectTheme
			})
		).resolves.toBeUndefined();
		expect(localStorage.getItem('app.theme')).toBeNull();
	});

	it.each([
		['save response fails', { saveOk: false }, /Theme save for "dark"/],
		['dark DOM attribute missing', { setDomOnDark: false }, /after choosing dark: expected data-theme=dark/],
		['dark storage mirror missing', { setStorageOnDark: false }, /after choosing dark: expected storage=dark/],
		['pre-paint held reload drops dark', { keepOnHeldReload: false }, /pre-paint with theme request held/],
		['full reload drops dark', { keepOnFullReload: false }, /after full reload/],
		['follow-system leaves data-theme set', { clearDomOnFollow: false }, /after choosing follow-system: expected data-theme=null/],
		['follow-system leaves dark in storage', { followStorageValue: 'dark' }, /expected follow-system storage mirror, got dark/],
		['follow-system leaves light in storage', { followStorageValue: 'light' }, /expected follow-system storage mirror, got light/]
	] as const)('fails loudly when %s', async (_case, overrides, expectedError) => {
		const harness = createThemeHarness(overrides);
		await expect(
			assertThemePerPerson(harness.page, {
				themePath: '/api/settings/theme',
				storageKey: 'app.theme',
				openMenu: harness.openMenu,
				selectTheme: harness.selectTheme
			})
		).rejects.toThrow(expectedError);
		if ('keepOnHeldReload' in overrides) {
			expect(harness.unrouted).toEqual(['**/api/settings/theme']);
		}
	});
});
