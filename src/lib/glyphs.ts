/** The two strokes of the ear, drawn on a 24 by 24 grid, shared by EarMark and HearingSwitch. */
export const earPaths = ['M6 10a6 6 0 1 1 12 0c0 3.2-3 4-3 7a3 3 0 0 1-6 0', 'M9.5 10a2.5 2.5 0 0 1 5 0'] as const;

/** The outline and the pupil of the eye, on the same grid, shared by EarMark and HearingSwitch. */
export const eyePaths = [
	'M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12z',
	'M14.8 12a2.8 2.8 0 1 1-5.6 0a2.8 2.8 0 1 1 5.6 0z'
] as const;

/** The stroke through an ear or an eye that shows its sense is not working, on the same grid. */
export const strikePath = 'M4 4l16 16';
