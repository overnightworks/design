# Generated from the catalogs by design-catalogs. Do not edit.
# fmt: off
from collections.abc import Mapping
from string import Formatter
from typing import Final, Literal, TypedDict, Unpack, cast, overload

type Key = Literal[
    'signIn.loggedOut',
    'signIn.logIn',
    'signIn.loginFailed',
    'signIn.loginFailedBanner',
    'signIn.tryAgain',
    'signIn.noAccess',
    'signIn.noAccessSentence',
    'signIn.logOut',
    'signIn.signingIn',
    'signIn.inOtherWindow',
    'signIn.openInTab',
    'signIn.windowBlocked',
    'signIn.windowBlockedSentence',
    'signIn.signInUnfinished',
    'account.theme',
    'account.followSystem',
    'account.light',
    'account.dark',
    'account.logOut',
    'agent.call',
    'agent.calling',
    'agent.noAnswer',
    'agent.busy',
    'agent.askToLeave',
    'agent.callLabel',
    'agent.askToLeaveLabel',
    'agent.empty',
    'agent.notAllowed',
    'agent.ownerAbsent',
    'agent.placeFull',
    'agent.agentUnavailable',
    'agent.tryAgain',
    'hearing.agentMayHearMe',
    'hearing.iWantToHearAgent',
    'hearing.seeShort',
    'hearing.agentHearsYou',
    'hearing.agentHearsPerson',
    'hearing.hearSwitchName',
    'hearing.listenSwitchName',
    'hearing.seeSwitchName',
    'hearing.switchNotHearing',
    'hearing.agentNotHearingYou',
    'hearing.agentNotHearingPerson',
    'helperChat.send',
    'helperChat.thinking',
    'helperChat.ranTool',
    'helperChat.loading',
    'helperChat.composerLabel',
    'helperChat.listLabel',
    'helperChat.speaker',
    'helperChat.you',
    'legalLinks.name',
    'turnState.notEnabled',
    'turnState.busy',
    'turnState.budgetSpent',
    'turnState.unavailable',
    'aiMark.label',
    'seatRefusal.notKnownYes',
    'seatRefusal.agentsUnavailable',
]
type MessageKey = Literal[
    'signIn.loggedOut',
    'signIn.logIn',
    'signIn.loginFailed',
    'signIn.loginFailedBanner',
    'signIn.tryAgain',
    'signIn.noAccess',
    'signIn.noAccessSentence',
    'signIn.logOut',
    'signIn.signingIn',
    'signIn.inOtherWindow',
    'signIn.openInTab',
    'signIn.windowBlocked',
    'signIn.windowBlockedSentence',
    'signIn.signInUnfinished',
    'account.theme',
    'account.followSystem',
    'account.light',
    'account.dark',
    'account.logOut',
    'agent.call',
    'agent.calling',
    'agent.noAnswer',
    'agent.busy',
    'agent.askToLeave',
    'agent.callLabel',
    'agent.askToLeaveLabel',
    'agent.empty',
    'agent.notAllowed',
    'agent.ownerAbsent',
    'agent.placeFull',
    'agent.agentUnavailable',
    'agent.tryAgain',
    'hearing.agentMayHearMe',
    'hearing.iWantToHearAgent',
    'hearing.seeShort',
    'hearing.agentHearsYou',
    'hearing.agentHearsPerson',
    'hearing.hearSwitchName',
    'hearing.listenSwitchName',
    'hearing.seeSwitchName',
    'hearing.switchNotHearing',
    'hearing.agentNotHearingYou',
    'hearing.agentNotHearingPerson',
    'helperChat.send',
    'helperChat.thinking',
    'helperChat.ranTool',
    'helperChat.loading',
    'helperChat.composerLabel',
    'helperChat.listLabel',
    'helperChat.speaker',
    'helperChat.you',
    'legalLinks.name',
    'turnState.notEnabled',
    'turnState.busy',
    'turnState.budgetSpent',
    'turnState.unavailable',
    'aiMark.label',
    'seatRefusal.agentsUnavailable',
]
type Language = Literal[
    'de',
    'en',
]
type Category = Literal[
    'zero',
    'one',
    'two',
    'few',
    'many',
    'other',
]

SOURCE_LANGUAGE: Final[Language] = 'de'
LANGUAGES: Final[tuple[Language, ...]] = (
    'de',
    'en',
)
WORDS: Mapping[Language, Mapping[Key, str | Mapping[Category, str]]] = {
    'de': {
        'signIn.loggedOut': 'Du bist abgemeldet.',
        'signIn.logIn': 'Anmelden',
        'signIn.loginFailed': 'Anmeldung fehlgeschlagen',
        'signIn.loginFailedBanner': 'Die Anmeldung hat nicht geklappt. Bitte versuch es noch einmal.',
        'signIn.tryAgain': 'Erneut versuchen',
        'signIn.noAccess': 'Kein Zugang',
        'signIn.noAccessSentence': 'Du bist angemeldet, aber dieses Konto hat keinen Zugang zu {appName}. Bitte die Person, die {appName} betreibt, um Zugang.',
        'signIn.logOut': 'Abmelden',
        'signIn.signingIn': 'Anmeldung läuft',
        'signIn.inOtherWindow': 'Im anderen Fenster',
        'signIn.openInTab': 'In einem Tab öffnen',
        'signIn.windowBlocked': 'Fenster blockiert',
        'signIn.windowBlockedSentence': 'Dein Browser hat das Anmeldefenster blockiert.',
        'signIn.signInUnfinished': 'Die Anmeldung wurde nicht abgeschlossen.',
        'account.theme': 'Darstellung',
        'account.followSystem': 'System',
        'account.light': 'Hell',
        'account.dark': 'Dunkel',
        'account.logOut': 'Abmelden',
        'agent.call': 'Rufen',
        'agent.calling': 'Wird gerufen…',
        'agent.noAnswer': 'Keine Antwort',
        'agent.busy': 'Gerade beschäftigt',
        'agent.askToLeave': 'Bitten zu gehen',
        'agent.callLabel': '{name} rufen',
        'agent.askToLeaveLabel': '{name} bitten zu gehen',
        'agent.empty': 'Gerade ist kein Agent erreichbar.',
        'agent.notAllowed': 'Das darfst du bei diesem Agenten nicht.',
        'agent.ownerAbsent': 'Sein Besitzer ist nicht hier.',
        'agent.placeFull': 'Hier ist kein Platz für einen weiteren Agenten.',
        'agent.agentUnavailable': 'Der Agent ist gerade nicht erreichbar.',
        'agent.tryAgain': 'Das hat nicht geklappt. Versuch es noch einmal.',
        'hearing.agentMayHearMe': 'Agent darf mich hören',
        'hearing.iWantToHearAgent': 'Ich will den Agenten hören',
        'hearing.seeShort': 'Sehen',
        'hearing.agentHearsYou': '{agent} hört dich',
        'hearing.agentHearsPerson': '{agent} hört {name}',
        'hearing.hearSwitchName': 'Agent darf mich hören: {agent}',
        'hearing.listenSwitchName': 'Ich will den Agenten hören: {agent}',
        'hearing.seeSwitchName': 'Agent darf mich sehen: {agent}',
        'hearing.switchNotHearing': 'Hört gerade nicht: {reason}',
        'hearing.agentNotHearingYou': '{agent} hört dich gerade nicht: {reason}',
        'hearing.agentNotHearingPerson': '{agent} hört {name} gerade nicht: {reason}',
        'helperChat.send': 'Senden',
        'helperChat.thinking': '{name} denkt nach…',
        'helperChat.ranTool': 'Werkzeug benutzt: {tool}',
        'helperChat.loading': 'Chat wird geladen…',
        'helperChat.composerLabel': 'Nachricht an {name}',
        'helperChat.listLabel': 'Unterhaltung mit {name}',
        'helperChat.speaker': '{name}:',
        'helperChat.you': 'Du',
        'legalLinks.name': 'Rechtliches',
        'turnState.notEnabled': 'Nicht freigeschaltet',
        'turnState.busy': 'Gerade ausgelastet',
        'turnState.budgetSpent': 'Budget aufgebraucht',
        'turnState.unavailable': 'Gerade gestört',
        'aiMark.label': 'AI',
        'seatRefusal.notKnownYes': 'Hier ist ein Agent dabei. Du kannst dazukommen, sobald du in deinem Konto Ja zu Agenten gesagt hast.',
        'seatRefusal.agentsUnavailable': 'Agenten sind gerade nicht verfügbar, darum kannst du hier nicht dazukommen. Versuch es gleich noch einmal.',
    },
    'en': {
        'signIn.loggedOut': 'You are logged out.',
        'signIn.logIn': 'Log in',
        'signIn.loginFailed': 'Login failed',
        'signIn.loginFailedBanner': 'Sign-in did not work. Please try again.',
        'signIn.tryAgain': 'Try again',
        'signIn.noAccess': 'No access',
        'signIn.noAccessSentence': 'You are signed in, but this account has no access to {appName}. Ask the person who runs {appName} for access.',
        'signIn.logOut': 'Log out',
        'signIn.signingIn': 'Signing in',
        'signIn.inOtherWindow': 'In the other window',
        'signIn.openInTab': 'Open in a tab',
        'signIn.windowBlocked': 'Window blocked',
        'signIn.windowBlockedSentence': 'Your browser blocked the sign-in window.',
        'signIn.signInUnfinished': 'Sign-in did not finish.',
        'account.theme': 'Theme',
        'account.followSystem': 'Follow system',
        'account.light': 'Light',
        'account.dark': 'Dark',
        'account.logOut': 'Log out',
        'agent.call': 'Call',
        'agent.calling': 'Calling…',
        'agent.noAnswer': 'No answer',
        'agent.busy': 'Busy right now',
        'agent.askToLeave': 'Ask to leave',
        'agent.callLabel': 'Call {name}',
        'agent.askToLeaveLabel': 'Ask to leave: {name}',
        'agent.empty': 'No agent is reachable right now.',
        'agent.notAllowed': 'You may not do that with this agent.',
        'agent.ownerAbsent': 'Its owner is not here.',
        'agent.placeFull': 'There is no room here for another agent.',
        'agent.agentUnavailable': 'The agent is not reachable right now.',
        'agent.tryAgain': 'That did not work. Please try again.',
        'hearing.agentMayHearMe': 'Agent may hear me',
        'hearing.iWantToHearAgent': 'I want to hear the agent',
        'hearing.seeShort': 'See',
        'hearing.agentHearsYou': '{agent} hears you',
        'hearing.agentHearsPerson': '{agent} hears {name}',
        'hearing.hearSwitchName': 'Agent may hear me: {agent}',
        'hearing.listenSwitchName': 'I want to hear the agent: {agent}',
        'hearing.seeSwitchName': 'Agent may see me: {agent}',
        'hearing.switchNotHearing': 'Not hearing right now: {reason}',
        'hearing.agentNotHearingYou': "{agent} isn't hearing you right now: {reason}",
        'hearing.agentNotHearingPerson': "{agent} isn't hearing {name} right now: {reason}",
        'helperChat.send': 'Send',
        'helperChat.thinking': '{name} is thinking…',
        'helperChat.ranTool': 'ran tool: {tool}',
        'helperChat.loading': 'Loading chat…',
        'helperChat.composerLabel': 'Message to {name}',
        'helperChat.listLabel': 'Conversation with {name}',
        'helperChat.speaker': '{name}:',
        'helperChat.you': 'You',
        'legalLinks.name': 'Legal',
        'turnState.notEnabled': 'Not enabled',
        'turnState.busy': 'At capacity right now',
        'turnState.budgetSpent': 'Out of budget',
        'turnState.unavailable': 'Not working right now',
        'aiMark.label': 'AI',
        'seatRefusal.notKnownYes': 'An agent is here. You can join once you have said yes to agents in your account.',
        'seatRefusal.agentsUnavailable': 'Agents are unavailable right now, so you cannot join here. Try again in a moment.',
    },
}


def plural_category(language: Language, count: int) -> Category:
    n = abs(count)
    match language:
        case 'de':
            if (n == 1):
                return 'one'
            return 'other'
        case 'en':
            if (n == 1):
                return 'one'
            return 'other'


def _sentence(language: Language, key: Key, values: Mapping[str, str | int], /) -> str:
    if language not in WORDS:
        raise KeyError(f'unknown language {language!r}; the languages are {list(WORDS)}')
    if key not in WORDS[language]:
        family = key.rpartition('.')[0]
        is_family = any(name == family and not isinstance(entry, str) for name, entry in WORDS[language].items())
        hint = f'; a plural family is named by its family key {family!r}' if is_family else ''
        raise KeyError(f'unknown key {key!r}{hint}')
    words = WORDS[language][key]
    count = values.get('count')
    if isinstance(words, str):
        sentence, counted = words, False
    elif not isinstance(count, int):
        raise TypeError(f'{key!r} is a plural family: pass count')
    else:
        sentence, counted = words.get(plural_category(language, count), words['other']), True
    named = {name for _, name, _, _ in Formatter().parse(sentence) if name is not None}
    # A family's sentence may leave out the count.
    unknown = values.keys() - named - ({'count'} if counted else set())
    if missing := named - values.keys():
        raise TypeError(f'{key!r} in {language!r} is missing the gaps {sorted(missing)}')
    if unknown:
        raise TypeError(f'{key!r} in {language!r} has no gaps {sorted(unknown)}')
    return sentence.format(**values)


def text(language: Language, key: Key, /, *, count: int | None = None, **gaps: str) -> str:
    return _sentence(language, key, gaps if count is None else {**gaps, 'count': count})


_MARKED_KEYS: Final[frozenset[str]] = frozenset({
    'seatRefusal.notKnownYes',
})


class Message(TypedDict):
    """The token of a text for a person: a catalog key and its values."""

    key: MessageKey
    values: dict[str, str | int]


def _check_values(key: Key, values: Mapping[str, str | int], /) -> None:
    for name, value in values.items():
        if not isinstance(cast('object', name), str):
            raise TypeError(f'{key!r}: the gap name {name!r} is no string')
        if name == 'count':
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f'{key!r}: the gap {name!r} takes an integer, not {value!r}')
        elif not isinstance(value, str):
            raise TypeError(f'{key!r}: the gap {name!r} takes a string, not {value!r}')


class _Values1(TypedDict):
    appName: str


class _Values2(TypedDict):
    name: str


class _Values3(TypedDict):
    agent: str


class _Values4(TypedDict):
    agent: str
    name: str


class _Values5(TypedDict):
    reason: str


class _Values6(TypedDict):
    agent: str
    reason: str


class _Values7(TypedDict):
    agent: str
    name: str
    reason: str


class _Values8(TypedDict):
    tool: str


@overload
def message(
    key: Literal[
        'signIn.loggedOut',
        'signIn.logIn',
        'signIn.loginFailed',
        'signIn.loginFailedBanner',
        'signIn.tryAgain',
        'signIn.noAccess',
        'signIn.logOut',
        'signIn.signingIn',
        'signIn.inOtherWindow',
        'signIn.openInTab',
        'signIn.windowBlocked',
        'signIn.windowBlockedSentence',
        'signIn.signInUnfinished',
        'account.theme',
        'account.followSystem',
        'account.light',
        'account.dark',
        'account.logOut',
        'agent.call',
        'agent.calling',
        'agent.noAnswer',
        'agent.busy',
        'agent.askToLeave',
        'agent.empty',
        'agent.notAllowed',
        'agent.ownerAbsent',
        'agent.placeFull',
        'agent.agentUnavailable',
        'agent.tryAgain',
        'hearing.agentMayHearMe',
        'hearing.iWantToHearAgent',
        'hearing.seeShort',
        'helperChat.send',
        'helperChat.loading',
        'helperChat.you',
        'legalLinks.name',
        'turnState.notEnabled',
        'turnState.busy',
        'turnState.budgetSpent',
        'turnState.unavailable',
        'aiMark.label',
        'seatRefusal.agentsUnavailable',
    ],
    /,
) -> Message: ...
@overload
def message(
    key: Literal[
        'signIn.noAccessSentence',
    ],
    /,
    **values: Unpack[_Values1],
) -> Message: ...
@overload
def message(
    key: Literal[
        'agent.callLabel',
        'agent.askToLeaveLabel',
        'helperChat.thinking',
        'helperChat.composerLabel',
        'helperChat.listLabel',
        'helperChat.speaker',
    ],
    /,
    **values: Unpack[_Values2],
) -> Message: ...
@overload
def message(
    key: Literal[
        'hearing.agentHearsYou',
        'hearing.hearSwitchName',
        'hearing.listenSwitchName',
        'hearing.seeSwitchName',
    ],
    /,
    **values: Unpack[_Values3],
) -> Message: ...
@overload
def message(
    key: Literal[
        'hearing.agentHearsPerson',
    ],
    /,
    **values: Unpack[_Values4],
) -> Message: ...
@overload
def message(
    key: Literal[
        'hearing.switchNotHearing',
    ],
    /,
    **values: Unpack[_Values5],
) -> Message: ...
@overload
def message(
    key: Literal[
        'hearing.agentNotHearingYou',
    ],
    /,
    **values: Unpack[_Values6],
) -> Message: ...
@overload
def message(
    key: Literal[
        'hearing.agentNotHearingPerson',
    ],
    /,
    **values: Unpack[_Values7],
) -> Message: ...
@overload
def message(
    key: Literal[
        'helperChat.ranTool',
    ],
    /,
    **values: Unpack[_Values8],
) -> Message: ...
def message(key: MessageKey, /, **values: str | int) -> Message:
    return message_of(key, values)


def _check_shape(key: object, values: object, shown: object, /) -> None:
    if not isinstance(key, str) or not isinstance(values, Mapping):
        raise TypeError(f'a message is a key and its values, not {shown!r}')


def message_of(key: MessageKey, values: Mapping[str, str | int], /) -> Message:
    _check_shape(key, values, (key, values))
    if key in _MARKED_KEYS:
        raise TypeError(f'{key!r} has a marked part, which a message does not carry')
    _check_values(key, values)
    _sentence(SOURCE_LANGUAGE, key, values)
    return {'key': key, 'values': dict(values)}


def _check_message(message: object, /) -> None:
    shown: object = message
    row: Mapping[object, object] = cast('Mapping[object, object]', message) if isinstance(message, Mapping) else {}
    _check_shape(row.get('key'), row.get('values'), shown)


def message_text(language: Language, message: Message, /) -> str:
    _check_message(message)
    _check_values(message['key'], message['values'])
    return _sentence(language, message['key'], message['values'])
