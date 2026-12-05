import { evaluateRenderPass } from '../../src/design/render-pass.js';

export interface Viewport {
	readonly width: number;
	readonly height: number;
}

/** Canonical mobile and desktop viewports for language render passes. */
export const RENDER_PASS_VIEWPORTS = {
	mobile: { width: 390, height: 844 },
	desktop: { width: 1280, height: 800 }
} as const satisfies Record<string, Viewport>;

export type RenderPassViewportName = keyof typeof RENDER_PASS_VIEWPORTS;

export interface ConsoleMessageLike {
	type(): string;
	text(): string;
}

export interface RenderPassPage {
	evaluate<R, Arg>(pageFunction: (arg: Arg) => R | Promise<R>, arg: Arg): Promise<R>;
	on(event: 'console', listener: (message: ConsoleMessageLike) => void): unknown;
	on(event: 'pageerror', listener: (error: Error) => void): unknown;
}

export interface RenderPassOptions {
	readonly language: string;
	readonly catalogKeys: readonly string[];
	readonly allowConsoleStatuses?: readonly number[];
	readonly allowOverflowSelectors?: readonly string[];
}

interface RecordedPageError {
	readonly kind: 'console' | 'pageerror';
	readonly message: string;
}

const CONSOLE_STATUS = /\bstatus of (\d{3})\b/;
const recordedErrors = new WeakMap<RenderPassPage, RecordedPageError[]>();

/** Records console errors and uncaught page errors on `page` for subsequent `assertRenderPass` checks. */
export function watchPageErrors(page: RenderPassPage): void {
	if (recordedErrors.has(page)) return;
	const entries: RecordedPageError[] = [];
	recordedErrors.set(page, entries);
	page.on('console', (message) => {
		if (message.type() === 'error') {
			entries.push({ kind: 'console', message: message.text() });
		}
	});
	page.on('pageerror', (error) => {
		entries.push({ kind: 'pageerror', message: error.message });
	});
}

function isAllowedConsoleError(message: string, allowConsoleStatuses: readonly number[]): boolean {
	const match = CONSOLE_STATUS.exec(message);
	return match !== null && allowConsoleStatuses.includes(Number(match[1]));
}

/** Asserts `<html lang>`, no leaked catalog keys, no `[object Object]`, no uncalled function source, no horizontal overflow, and no unexpected page/console errors. */
export async function assertRenderPass(page: RenderPassPage, options: RenderPassOptions): Promise<void> {
	const domFindings = await page.evaluate(evaluateRenderPass, {
		language: options.language,
		catalogKeys: options.catalogKeys,
		allowOverflowSelectors: options.allowOverflowSelectors
	});

	const allowConsoleStatuses = options.allowConsoleStatuses ?? [];
	const recorded = recordedErrors.get(page);
	const errorFindings: string[] = [];
	if (recorded) {
		for (const entry of recorded.splice(0)) {
			if (entry.kind === 'console' && isAllowedConsoleError(entry.message, allowConsoleStatuses)) {
				continue;
			}
			errorFindings.push(`${entry.kind}: ${entry.message}`);
		}
	}

	const findings = [...domFindings, ...errorFindings];
	if (findings.length > 0) {
		throw new Error(`Render pass failed (${options.language}):\n- ${findings.join('\n- ')}`);
	}
}
