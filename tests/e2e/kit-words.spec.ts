import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { expect, test } from './coverage.ts';
import type { KitLanguage } from 'overnightworks-design';
import { loadWords } from '../../src/lib/words/index.ts';
import { consumerOutput, loadKitWordsUnderNode, origin, routeTo } from './build-consumer.ts';

const catalogs = join(dirname(fileURLToPath(import.meta.url)), '../../src/catalogs');
const languages = readdirSync(catalogs)
	.filter((name) => name.endsWith('.po'))
	.map((name) => name.slice(0, -'.po'.length))
	.sort();
/** A key the consumer page never reads, so only a words chunk holds it. */
const firstKey = /^msgctxt "(.+)"$/m.exec(readFileSync(join(catalogs, 'de.po'), 'utf8'))![1];

test.describe('the kit words in a production consumer', () => {
	const outDir = consumerOutput('imported');

	test('emit one chunk per kit language, outside the entry chunk', () => {
		const assets = join(outDir, 'assets');
		const html = readFileSync(join(outDir, 'index.html'), 'utf8');
		const entryAssets = [...html.matchAll(/assets\/([^"' >]+\.js)/g)].map((match) => match[1]);
		expect(entryAssets.length).toBeGreaterThan(0);
		for (const entry of entryAssets) {
			expect(readFileSync(join(assets, entry), 'utf8')).not.toContain(`"${firstKey}"`);
		}
		const chunks = readdirSync(assets).filter(
			(name) => name.endsWith('.js') && readFileSync(join(assets, name), 'utf8').includes(`"${firstKey}"`)
		);
		expect(chunks).toHaveLength(languages.length);
	});

	for (const language of languages as KitLanguage[]) {
		test(`load the ${language} words in the browser`, async ({ page }) => {
			const words = await loadWords(language);
			await routeTo(page, outDir);
			await page.goto(`${origin}/?words=${language}`);
			await expect(page.getByRole('status')).toHaveText(words['account.logOut']);
		});

		test(`load the ${language} words under Node`, async () => {
			const words = await loadWords(language);
			expect((await loadKitWordsUnderNode(language))['account.logOut']).toBe(words['account.logOut']);
		});
	}
});
