from typing import TYPE_CHECKING, Protocol, TypedDict

from design.catalogs.catalog import PluralCategory, RawEntry

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from design.catalogs.catalog import SourceCatalog, TranslationCatalog

FILE = "frontend/src/lib/catalogs/de.po"
TRANSLATION_FILE = "frontend/src/lib/catalogs/pl.po"
GERMAN = frozenset({PluralCategory.ONE, PluralCategory.OTHER})
POLISH = frozenset({PluralCategory.ONE, PluralCategory.FEW, PluralCategory.MANY, PluralCategory.OTHER})
JAPANESE = frozenset({PluralCategory.OTHER})

type CatalogSpec = tuple[str, Mapping[str, str]]
type EveryKind = tuple[CatalogSpec, CatalogSpec, CatalogSpec]


class MessageToken(TypedDict):
    key: str
    values: dict[str, str | int]


class WordsModule(Protocol):
    SOURCE_LANGUAGE: str
    LANGUAGES: tuple[str, ...]
    WORDS: Mapping[str, Mapping[str, str | Mapping[str, str]]]
    Message: type[object]

    def text(self, language: str, key: str, /, **values: object) -> str: ...
    def plural_category(self, language: str, count: int, /) -> str: ...
    def message(self, key: str, /, **values: object) -> MessageToken: ...
    def message_of(self, key: object, values: object, /) -> MessageToken: ...
    def message_text(self, language: str, message: object, /) -> str: ...


class CatalogBuilder(Protocol):
    def __call__[T: (SourceCatalog, TranslationCatalog)](
        self, kind: type[T], language: str, texts: Mapping[str, str]
    ) -> T: ...


class SourceCatalogBuilder(Protocol):
    def __call__(self, **texts: str) -> SourceCatalog: ...


class ModuleTextBuilder(Protocol):
    def __call__(self, source: CatalogSpec, *translations: CatalogSpec, messages: bool = True) -> str: ...


class BlockBuilder(Protocol):
    def __call__(self, context: str | None, text: str, translation: str = "", *, fuzzy: bool = False) -> str: ...


class CatalogTextBuilder(Protocol):
    def __call__(self, *blocks: str, language: str = ...) -> str: ...


class DeclareWriter(Protocol):
    def __call__(self, **table: str | bool) -> None: ...


class RunLoader(Protocol):
    def __call__(self, probe: str, *catalogs: CatalogSpec, messages: bool = True) -> object: ...


class MessagesProbe(Protocol):
    def __call__(self, tokens: Sequence[MessageToken], after: str = "") -> str: ...


class MessageConstructor(Protocol):
    def __call__(self, key: str, /, **values: object) -> MessageToken: ...


class RenderTexts(Protocol):
    def __call__(self, *texts: str) -> str: ...


class TranslationFamilyCatalog(Protocol):
    def __call__(self, language: str, **texts: str) -> TranslationCatalog: ...


def entry(
    context: str | None, text: str, translation: str = "", *, fuzzy: bool = False, plural: bool = False
) -> RawEntry:
    return RawEntry(context=context, text=text, translation=translation, fuzzy=fuzzy, plural=plural)


def family(key: str, **texts: str) -> tuple[RawEntry, ...]:
    """The entries of one plural family as the source catalog writes them, by category."""
    return tuple(entry(f"{key}.{category}", text) for category, text in texts.items())
