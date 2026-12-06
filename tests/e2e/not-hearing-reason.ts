import type { KitLanguage } from 'overnightworks-design';

/**
 * The app's side of not hearing: a plain sentence in the page's language, which the kit shows as it is. A
 * long one cannot fit a tile.
 */
export function notHearingReasonOf(language: KitLanguage, long = false): string {
	const sentence = language === 'de' ? 'Der Sprachdienst ist gerade ausgelastet.' : 'The speech service is busy right now.';
	return long ? Array.from({ length: 8 }, () => sentence).join(' ') : sentence;
}
