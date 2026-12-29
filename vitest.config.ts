import { svelte } from '@sveltejs/vite-plugin-svelte';
import type { Warning } from 'svelte/compiler';
import { defineConfig } from 'vitest/config';

// Svelte's a11y_no_noninteractive_tabindex and axe's scrollable-region-focusable contradict each other for a scrolling region, and a person without a pointer needs the focus to scroll the message list.
const compilerOptions = {
	warningFilter: (warning: Warning) =>
		!(warning.code === 'a11y_no_noninteractive_tabindex' && warning.filename?.endsWith('src/lib/HelperChat.svelte'))
};

export default defineConfig({
	plugins: [
		// The root holds the one Svelte plugin: svelte-check reads compiler options from the root only, and each project inherits it.
		// The consumer build is a production compile; the client project tests that compile, so one branch has one entry in both reports.
		svelte({ compilerOptions, dynamicCompileOptions: ({ compileOptions }) => (compileOptions.generate === 'client' ? { dev: false } : undefined) })
	],
	test: {
		sequence: { shuffle: true },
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
				resolve: { conditions: ['browser'] },
				test: {
					name: 'client',
					include: ['src/**/*.test.ts'],
					exclude: ['src/**/*.ssr.test.ts'],
					environment: 'jsdom'
				}
			},
			{
				test: { name: 'server', include: ['src/**/*.ssr.test.ts'], environment: 'node' }
			}
		]
	}
});
