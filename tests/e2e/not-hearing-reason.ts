import type { KitLanguage } from 'overnightworks-design';

/**
 * The app's side of not hearing: a plain sentence in the page's language, which the kit shows as it is. A
 * long one cannot fit a tile.
 */
export function notHearingReasonOf(language: KitLanguage, long = false): string {
	const sentence = language === 'de' ? 'Der Sprachdienst ist gerade ausgelastet.' : 'The speech service is busy right now.';
	return long ? Array.from({ length: 8 }, () => sentence).join(' ') : sentence;
}

/** A reason too wide to share a line with the agent's name on a tile, yet narrow enough for a line of its own. */
export function secondLineReasonOf(language: KitLanguage): string {
	return language === 'de' ? 'Sprachdienst belegt' : 'Speech service busy';
}

/** A reason that needs three lines on a tile, so the pill grows past two. */
export function threeLinesReasonOf(language: KitLanguage): string {
	return language === 'de'
		? 'Der Sprachdienst ist gerade ausgelastet, bitte warte einen Moment.'
		: 'The speech service is busy right now, please wait a moment.';
}

/** A reason holding one word wider than any tile, which can only break inside the word. */
export function longWordReasonOf(language: KitLanguage): string {
	return language === 'de'
		? 'Sprachdiensterreichbarkeitspruefungsfehlerbehebungsprotokoll'
		: 'speech_service_availability_check_failure_recovery_protocol_identifier';
}

/** A reason short enough to share a line with the agent's name on a tile. */
export function shortReasonOf(language: KitLanguage): string {
	return language === 'de' ? 'Belegt' : 'Busy';
}
