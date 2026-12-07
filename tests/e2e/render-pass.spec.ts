import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import type { Page } from '@playwright/test';
import { createInstrumenter } from 'istanbul-lib-instrument';
import { assertRenderPass, standardSizes, type RenderPassOptions, type RenderPassPage } from 'overnightworks-design/testing';
import { origin, routeTo } from './build-consumer.ts';
import { expect, test } from './coverage.ts';

/** One page state of the fixture, the options the check runs with, and what it raises: the exact error, a part of a usage error, or nothing. */
interface Case {
	name: string;
	show: string[];
	options: RenderPassOptions;
	error?: string;
	usageError?: string;
}

const fixtureDirectory = fileURLToPath(new URL('./render-pass', import.meta.url));
const scriptPath = fileURLToPath(new URL('../../src/design/render-pass.js', import.meta.url));
const cases: Case[] = JSON.parse(readFileSync(join(fixtureDirectory, 'expected.json'), 'utf8'));

async function openFixture(page: Page, show: string[]): Promise<void> {
	await page.setViewportSize(standardSizes[1]);
	await routeTo(page.context(), fixtureDirectory);
	await page.goto(`${origin}/fixture.html?show=${show.join(',')}`);
}

async function expectOutcome(run: Promise<void>, { error, usageError }: Case): Promise<void> {
	if (error !== undefined) {
		await expect(run).rejects.toMatchObject({ message: error });
	} else if (usageError !== undefined) {
		await expect(run).rejects.toThrow(usageError);
	} else {
		await expect(run).resolves.toBeUndefined();
	}
}

/** The page the check runs on, asked for the Istanbul-instrumented text of the script file in place of the text the wrapper sends, so its counters reach the merge. */
function pageRunningTheInstrumentedScript(page: Page): RenderPassPage {
	const instrument = (text: string) =>
		createInstrumenter({ esModules: true, coverageGlobalScope: 'globalThis', coverageGlobalScopeFunc: false, preserveComments: true })
			.instrumentSync(text, scriptPath);
	const shipped = readFileSync(scriptPath, 'utf8');
	// The counters sit in front of the exported function on its line, so the keyword is dropped wherever it stands.
	const withoutExport = (text: string) => text.replace('export default ', '');
	return {
		evaluate: (expression) => {
			if (!expression.includes(withoutExport(shipped))) {
				throw new Error('The wrapper did not send the script file whole.');
			}
			return page.evaluate(expression.replace(withoutExport(shipped), () => withoutExport(instrument(shipped))));
		}
	};
}

test.describe('the render pass of overnightworks-design/testing, from the packed tarball', () => {
	for (const testCase of cases) {
		test(`finds ${testCase.name}`, async ({ page }) => {
			await openFixture(page, testCase.show);
			await expectOutcome(assertRenderPass(page, testCase.options), testCase);
		});
	}
});

test.describe('the render pass script of the checkout, which the tarball ships byte for byte, counted in the browser', () => {
	for (const testCase of cases) {
		test(`finds ${testCase.name}`, async ({ page }) => {
			await openFixture(page, testCase.show);
			await expectOutcome(assertRenderPass(pageRunningTheInstrumentedScript(page), testCase.options), testCase);
		});
	}
});
