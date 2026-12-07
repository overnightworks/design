from design.catalogs.catalog import PluralCategory, RawEntry

FILE = "frontend/src/lib/catalogs/de.po"
TRANSLATION_FILE = "frontend/src/lib/catalogs/pl.po"
GERMAN = frozenset({PluralCategory.ONE, PluralCategory.OTHER})
POLISH = frozenset({PluralCategory.ONE, PluralCategory.FEW, PluralCategory.MANY, PluralCategory.OTHER})
JAPANESE = frozenset({PluralCategory.OTHER})


def entry(context, text, translation="", *, fuzzy=False, plural=False):
    return RawEntry(context=context, text=text, translation=translation, fuzzy=fuzzy, plural=plural)


def family(key, **texts):
    """The entries of one plural family as the source catalog writes them, by category."""
    return tuple(entry(f"{key}.{category}", text) for category, text in texts.items())
