/** Every offered language beyond `source`, preserving the offered order. */
export function furtherLanguages<Language extends string>(
	languages: readonly Language[],
	source: Language
): Language[] {
	return languages.filter((language) => language !== source);
}
