import { describe, expect, it } from 'vitest';
import { languages, loadWords, type Language } from './words/index.ts';

const sentences: Record<Language, Record<'notKnownYes' | 'agentsUnavailable', string>> = {
	de: {
		notKnownYes:
			'Hier ist ein Agent dabei. Du kannst dazukommen, sobald du in deinem Konto Ja zu Agenten gesagt hast.',
		agentsUnavailable:
			'Agenten sind gerade nicht verfügbar, darum kannst du hier nicht dazukommen. Versuch es gleich noch einmal.'
	},
	en: {
		notKnownYes:
			'An agent is here. You can join once you have said yes to agents in your account.',
		agentsUnavailable:
			'Agents are unavailable right now, so you cannot join here. Try again in a moment.'
	}
};

describe.each(languages)('the seat refusal words in %s', (language) => {
	it('marks the switch part of seatRefusal.notKnownYes and holds no link target (LANG-25)', async () => {
		const parts = (await loadWords(language))['seatRefusal.notKnownYes'];
		const marked = parts.filter((part) => typeof part !== 'string');
		expect(marked).toHaveLength(1);
		expect(marked[0].marker).toBe('switch');
		expect(parts.map((part) => (typeof part === 'string' ? part : part.text)).join('')).toBe(
			sentences[language].notKnownYes
		);
	});

	it('words seatRefusal.agentsUnavailable as one plain sentence', async () => {
		expect((await loadWords(language))['seatRefusal.agentsUnavailable']).toBe(
			sentences[language].agentsUnavailable
		);
	});
});
