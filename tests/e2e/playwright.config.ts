import { defineConfig } from '@playwright/test';

export default defineConfig({
	testDir: '.',
	testMatch: '*.spec.ts',
	globalSetup: './global-setup.ts',
	workers: 4,
	fullyParallel: true,
	reporter: 'list',
	timeout: 120_000,
	use: { screenshot: 'only-on-failure', trace: 'retain-on-failure' },
	// Firefox sizes the rows of a collapsed-border table differently from Chromium, and apps run the render pass there too.
	projects: [{ name: 'chromium' }, { name: 'firefox', use: { browserName: 'firefox' }, testMatch: 'render-pass.spec.ts' }]
});
