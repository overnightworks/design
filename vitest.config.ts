import { svelte } from '@sveltejs/vite-plugin-svelte';
import type { Warning } from 'svelte/compiler';
import { defineConfig } from 'vitest/config';

// Svelte's a11y_no_noninteractive_tabindex and axe's scrollable-region-focusable contradict each other for a scrolling region, and a person without a pointer needs the focus to scroll the message list.
const compilerOptions = {
	warningFilter: (warning: Warning) =>
		!(warning.code === 'a11y_no_noninteractive_tabindex' && warning.filename?.endsWith('src/lib/HelperChat.svelte'))
};

// A project that inherits nothing reads its own order setting, not the root's.
const shuffle = true;

export default defineConfig({
	// svelte-check reads compiler options from the root plugins only, never from a project's.
	plugins: [svelte({ compilerOptions })],
	test: {
		sequence: { shuffle },
		coverage: {
			// Istanbul counts the branches the instrumented consumer build counts in the browser, so `pnpm run coverage:merge` can add the two reports up. Only the client project is counted: the server compile is behaviour proof, run without coverage.
			provider: 'istanbul',
			reporter: [['json', { file: 'unit.json' }], ['json-summary', { file: '../unit-summary.json' }], 'text-summary'],
			reportsDirectory: 'coverage/remapped',
			include: ['src/lib/**'],
			// The generated words hold the catalogs' data and the loader of their languages; the consumer build and tests/catalogs prove them.
			exclude: ['**/*.test.*', 'src/lib/words/**']
		},
		projects: [
			{
				// The consumer build is a production compile; the unit layer tests that compile, so one branch has one entry in both reports. It inherits nothing, or the root plugin would compile beside this one.
				extends: false,
				plugins: [svelte({ compilerOptions: { ...compilerOptions, dev: false } })],
				resolve: { conditions: ['browser'] },
				test: {
					name: 'client',
					sequence: { shuffle },
					include: ['src/**/*.test.ts'],
					exclude: ['src/**/*.ssr.test.ts'],
					environment: 'jsdom'
				}
			},
			{
				extends: true,
				test: { name: 'server', include: ['src/**/*.ssr.test.ts'], environment: 'node' }
			}
		]
	}
});
