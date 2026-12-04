import { languages, sourceLanguage } from '../lib/words/index.ts';

/** The kit languages beyond the source language; a suite checks its behaviour in the source language and renders once per one of these. */
export const furtherLanguages = languages.filter((language) => language !== sourceLanguage);
