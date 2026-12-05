export type PersistedThemeChoice = 'follow-system' | 'light' | 'dark';

export interface ThemeResponseLike {
	url(): string;
	ok(): boolean;
	request(): { method(): string };
}

export interface ThemeRouteLike {
	continue(): Promise<void>;
}

export interface ThemePerPersonPage {
	emulateMedia(options: { colorScheme: 'light' | 'dark' }): Promise<void>;
	evaluate<R, Arg>(pageFunction: (arg: Arg) => R | Promise<R>, arg: Arg): Promise<R>;
	reload(options?: { waitUntil?: 'load' | 'domcontentloaded' }): Promise<unknown>;
	waitForResponse(
		predicate: (response: ThemeResponseLike) => boolean | Promise<boolean>
	): Promise<ThemeResponseLike>;
	route(url: string, handler: (route: ThemeRouteLike) => void | Promise<void>): Promise<void>;
	unroute(url: string): Promise<void>;
}

export interface ThemePerPersonOptions<Page extends ThemePerPersonPage = ThemePerPersonPage> {
	readonly themePath: string;
	readonly storageKey: string;
	readonly openMenu: (page: Page) => Promise<void>;
	readonly selectTheme: (page: Page, choice: PersistedThemeChoice) => Promise<void>;
}

interface ThemeState {
	readonly domTheme: string | null;
	readonly storedTheme: string | null;
}

const SAVE_METHODS = new Set(['PUT', 'PATCH', 'POST']);

function readThemeState(page: ThemePerPersonPage, storageKey: string): Promise<ThemeState> {
	return page.evaluate(
		(key) => ({
			domTheme: document.documentElement.dataset.theme ?? null,
			storedTheme: localStorage.getItem(key)
		}),
		storageKey
	);
}

function expectTheme(state: ThemeState, expectedDom: string | null, expectedStored: string | null, phase: string): void {
	if (state.domTheme !== expectedDom) {
		throw new Error(`${phase}: expected data-theme=${String(expectedDom)}, got ${String(state.domTheme)}`);
	}
	if (expectedStored !== null && state.storedTheme !== expectedStored) {
		throw new Error(`${phase}: expected storage=${expectedStored}, got ${String(state.storedTheme)}`);
	}
	if (expectedStored === null && (state.storedTheme === 'dark' || state.storedTheme === 'light')) {
		throw new Error(`${phase}: expected follow-system storage mirror, got ${state.storedTheme}`);
	}
}

async function chooseAndSave<Page extends ThemePerPersonPage>(
	page: Page,
	options: ThemePerPersonOptions<Page>,
	choice: PersistedThemeChoice
): Promise<void> {
	await options.openMenu(page);
	const saved = page.waitForResponse(
		(response) => response.url().includes(options.themePath) && SAVE_METHODS.has(response.request().method())
	);
	await options.selectTheme(page, choice);
	const response = await saved;
	if (!response.ok()) {
		throw new Error(`Theme save for "${choice}" to ${options.themePath} failed`);
	}
}

/** Verifies persisted per-person theme selection, pre-paint `localStorage` mirroring, reload persistence, and returning to `follow-system`. */
export async function assertThemePerPerson<Page extends ThemePerPersonPage>(
	page: Page,
	options: ThemePerPersonOptions<Page>
): Promise<void> {
	await page.emulateMedia({ colorScheme: 'light' });
	await chooseAndSave(page, options, 'dark');
	expectTheme(await readThemeState(page, options.storageKey), 'dark', 'dark', 'after choosing dark');

	const routePattern = `**${options.themePath}`;
	await page.route(routePattern, () => {});
	try {
		await page.reload({ waitUntil: 'domcontentloaded' });
		expectTheme(await readThemeState(page, options.storageKey), 'dark', 'dark', 'pre-paint with theme request held');
	} finally {
		await page.unroute(routePattern);
	}

	await page.reload({ waitUntil: 'load' });
	expectTheme(await readThemeState(page, options.storageKey), 'dark', 'dark', 'after full reload');

	await chooseAndSave(page, options, 'follow-system');
	expectTheme(await readThemeState(page, options.storageKey), null, null, 'after choosing follow-system');
}
