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

/** The page the check runs on with the whole script file served as an Istanbul-instrumented module, so its counters reach the merge. */
async function pageRunningTheInstrumentedScript(page: Page): Promise<RenderPassPage> {
	const instrumented = createInstrumenter({ esModules: true, coverageGlobalScope: 'globalThis', coverageGlobalScopeFunc: false, preserveComments: true })
		.instrumentSync(readFileSync(scriptPath, 'utf8'), scriptPath);
	await page.route(`${origin}/render-pass.js`, (route) => route.fulfill({ contentType: 'text/javascript', body: instrumented }));
	return {
		evaluate: (_function, options) =>
			page.evaluate(async ([url, given]) => (await import(url)).default(given), [`${origin}/render-pass.js`, options] as const)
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
			await expectOutcome(assertRenderPass(await pageRunningTheInstrumentedScript(page), testCase.options), testCase);
		});
	}
});
