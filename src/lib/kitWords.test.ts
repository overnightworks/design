import { describe, expect, it } from 'vitest';
import { languages, loadWords } from './words/index.ts';

describe.each(languages)('the seat refusal words in %s', (language) => {
	it('marks one switch part of seatRefusal.notKnownYes and holds no link target (LANG-25)', async () => {
		const parts = (await loadWords(language))['seatRefusal.notKnownYes'];
		const marked = parts.filter((part) => typeof part !== 'string');
		expect(marked).toHaveLength(1);
		expect(marked[0].marker).toBe('switch');
		expect(marked[0].text).not.toBe('');
		for (const part of parts) {
			const text = typeof part === 'string' ? part : part.text;
			expect(text).not.toMatch(/\{[#/]/);
		}
	});

	it('words seatRefusal.agentsUnavailable as one plain sentence without markers', async () => {
		const sentence = (await loadWords(language))['seatRefusal.agentsUnavailable'];
		expect(typeof sentence).toBe('string');
		expect(sentence).not.toBe('');
		expect(sentence).not.toMatch(/\{[#/]/);
	});
});
