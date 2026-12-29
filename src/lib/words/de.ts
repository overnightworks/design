// Generated from the de catalog by design-catalogs. Do not edit.

export const language = "de";
const numberFormat = new Intl.NumberFormat("de");
const pluralRules = new Intl.PluralRules("de");
// prettier-ignore
export type Words = {
    readonly "signIn.loggedOut": string;
    readonly "signIn.logIn": string;
    readonly "signIn.loginFailed": string;
    readonly "signIn.loginFailedBanner": string;
    readonly "signIn.tryAgain": string;
    readonly "signIn.noAccess": string;
    readonly "signIn.noAccessSentence": (gaps: { readonly appName: string }) => string;
    readonly "signIn.logOut": string;
    readonly "signIn.signingIn": string;
    readonly "signIn.inOtherWindow": string;
    readonly "signIn.openInTab": string;
    readonly "signIn.windowBlocked": string;
    readonly "signIn.windowBlockedSentence": string;
    readonly "signIn.signInUnfinished": string;
    readonly "account.theme": string;
    readonly "account.followSystem": string;
    readonly "account.light": string;
    readonly "account.dark": string;
    readonly "account.logOut": string;
    readonly "agent.call": string;
    readonly "agent.calling": string;
    readonly "agent.noAnswer": string;
    readonly "agent.busy": string;
    readonly "agent.askToLeave": string;
    readonly "agent.callLabel": (gaps: { readonly name: string }) => string;
    readonly "agent.askToLeaveLabel": (gaps: { readonly name: string }) => string;
    readonly "agent.empty": string;
    readonly "agent.notAllowed": string;
    readonly "agent.ownerAbsent": string;
    readonly "agent.placeFull": string;
    readonly "agent.agentUnavailable": string;
    readonly "agent.tryAgain": string;
    readonly "agent.notEveryoneAgreed": string;
    readonly "hearing.agentMayHearMe": string;
    readonly "hearing.iWantToHearAgent": string;
    readonly "hearing.seeShort": string;
    readonly "hearing.agentHearsYou": (gaps: { readonly agent: string }) => string;
    readonly "hearing.agentHearsPerson": (gaps: { readonly agent: string; readonly name: string }) => string;
    readonly "hearing.hearSwitchName": (gaps: { readonly agent: string }) => string;
    readonly "hearing.listenSwitchName": (gaps: { readonly agent: string }) => string;
    readonly "hearing.seeSwitchName": (gaps: { readonly agent: string }) => string;
    readonly "hearing.switchNotHearing": (gaps: { readonly reason: string }) => string;
    readonly "hearing.agentNotHearingYou": (gaps: { readonly agent: string; readonly reason: string }) => string;
    readonly "hearing.agentNotHearingPerson": (gaps: { readonly agent: string; readonly name: string; readonly reason: string }) => string;
    readonly "hearing.agentMaySeeYou": (gaps: { readonly agent: string }) => string;
    readonly "hearing.agentMaySeePerson": (gaps: { readonly agent: string; readonly name: string }) => string;
    readonly "hearing.agentHearsAndMaySeeYou": (gaps: { readonly agent: string }) => string;
    readonly "hearing.agentHearsAndMaySeePerson": (gaps: { readonly agent: string; readonly name: string }) => string;
    readonly "hearing.agentMaySeeNotHearingYou": (gaps: { readonly agent: string; readonly reason: string }) => string;
    readonly "hearing.agentMaySeeNotHearingPerson": (gaps: { readonly agent: string; readonly name: string; readonly reason: string }) => string;
    readonly "helperChat.send": string;
    readonly "helperChat.thinking": (gaps: { readonly name: string }) => string;
    readonly "helperChat.ranTool": (gaps: { readonly tool: string }) => string;
    readonly "helperChat.loading": string;
    readonly "helperChat.composerLabel": (gaps: { readonly name: string }) => string;
    readonly "helperChat.listLabel": (gaps: { readonly name: string }) => string;
    readonly "helperChat.speaker": (gaps: { readonly name: string }) => string;
    readonly "helperChat.you": string;
    readonly "legalLinks.name": string;
    readonly "turnState.notEnabled": string;
    readonly "turnState.busy": string;
    readonly "turnState.budgetSpent": string;
    readonly "turnState.unavailable": string;
    readonly "aiMark.label": string;
    readonly "aiMark.keeps": (count: number) => string;
    readonly "seatRefusal.notKnownYes": readonly (string | { readonly marker: "switch"; readonly text: string })[];
    readonly "seatRefusal.agentsUnavailable": string;
};
// prettier-ignore
export const words: Words = {
    "signIn.loggedOut": "Du bist abgemeldet.",
    "signIn.logIn": "Anmelden",
    "signIn.loginFailed": "Anmeldung fehlgeschlagen",
    "signIn.loginFailedBanner": "Die Anmeldung hat nicht geklappt. Bitte versuch es noch einmal.",
    "signIn.tryAgain": "Erneut versuchen",
    "signIn.noAccess": "Kein Zugang",
    "signIn.noAccessSentence": (gaps: { readonly appName: string }) => "Du bist angemeldet, aber dieses Konto hat keinen Zugang zu " + gaps.appName + ". Bitte die Person, die " + gaps.appName + " betreibt, um Zugang.",
    "signIn.logOut": "Abmelden",
    "signIn.signingIn": "Anmeldung läuft",
    "signIn.inOtherWindow": "Im anderen Fenster",
    "signIn.openInTab": "In einem Tab öffnen",
    "signIn.windowBlocked": "Fenster blockiert",
    "signIn.windowBlockedSentence": "Dein Browser hat das Anmeldefenster blockiert.",
    "signIn.signInUnfinished": "Die Anmeldung wurde nicht abgeschlossen.",
    "account.theme": "Darstellung",
    "account.followSystem": "System",
    "account.light": "Hell",
    "account.dark": "Dunkel",
    "account.logOut": "Abmelden",
    "agent.call": "Rufen",
    "agent.calling": "Wird gerufen…",
    "agent.noAnswer": "Keine Antwort",
    "agent.busy": "Gerade beschäftigt",
    "agent.askToLeave": "Bitten zu gehen",
    "agent.callLabel": (gaps: { readonly name: string }) => gaps.name + " rufen",
    "agent.askToLeaveLabel": (gaps: { readonly name: string }) => gaps.name + " bitten zu gehen",
    "agent.empty": "Gerade ist kein Agent erreichbar.",
    "agent.notAllowed": "Das darfst du bei diesem Agenten nicht.",
    "agent.ownerAbsent": "Sein Besitzer ist nicht hier.",
    "agent.placeFull": "Hier ist kein Platz für einen weiteren Agenten.",
    "agent.agentUnavailable": "Der Agent ist gerade nicht erreichbar.",
    "agent.tryAgain": "Das hat nicht geklappt. Versuch es noch einmal.",
    "agent.notEveryoneAgreed": "Hier hat jemand Nein zu Agenten gesagt.",
    "hearing.agentMayHearMe": "Agent darf mich hören",
    "hearing.iWantToHearAgent": "Ich will den Agenten hören",
    "hearing.seeShort": "Sehen",
    "hearing.agentHearsYou": (gaps: { readonly agent: string }) => gaps.agent + " hört dich",
    "hearing.agentHearsPerson": (gaps: { readonly agent: string; readonly name: string }) => gaps.agent + " hört " + gaps.name,
    "hearing.hearSwitchName": (gaps: { readonly agent: string }) => "Agent darf mich hören: " + gaps.agent,
    "hearing.listenSwitchName": (gaps: { readonly agent: string }) => "Ich will den Agenten hören: " + gaps.agent,
    "hearing.seeSwitchName": (gaps: { readonly agent: string }) => "Agent darf mich sehen: " + gaps.agent,
    "hearing.switchNotHearing": (gaps: { readonly reason: string }) => "Hört gerade nicht: " + gaps.reason,
    "hearing.agentNotHearingYou": (gaps: { readonly agent: string; readonly reason: string }) => gaps.agent + " hört dich gerade nicht: " + gaps.reason,
    "hearing.agentNotHearingPerson": (gaps: { readonly agent: string; readonly name: string; readonly reason: string }) => gaps.agent + " hört " + gaps.name + " gerade nicht: " + gaps.reason,
    "hearing.agentMaySeeYou": (gaps: { readonly agent: string }) => gaps.agent + " darf dich sehen",
    "hearing.agentMaySeePerson": (gaps: { readonly agent: string; readonly name: string }) => gaps.agent + " darf " + gaps.name + " sehen",
    "hearing.agentHearsAndMaySeeYou": (gaps: { readonly agent: string }) => gaps.agent + " hört dich und darf dich sehen",
    "hearing.agentHearsAndMaySeePerson": (gaps: { readonly agent: string; readonly name: string }) => gaps.agent + " hört " + gaps.name + " und darf " + gaps.name + " sehen",
    "hearing.agentMaySeeNotHearingYou": (gaps: { readonly agent: string; readonly reason: string }) => gaps.agent + " darf dich sehen, hört dich aber gerade nicht: " + gaps.reason,
    "hearing.agentMaySeeNotHearingPerson": (gaps: { readonly agent: string; readonly name: string; readonly reason: string }) => gaps.agent + " darf " + gaps.name + " sehen, hört " + gaps.name + " aber gerade nicht: " + gaps.reason,
    "helperChat.send": "Senden",
    "helperChat.thinking": (gaps: { readonly name: string }) => gaps.name + " denkt nach…",
    "helperChat.ranTool": (gaps: { readonly tool: string }) => "Werkzeug benutzt: " + gaps.tool,
    "helperChat.loading": "Chat wird geladen…",
    "helperChat.composerLabel": (gaps: { readonly name: string }) => "Nachricht an " + gaps.name,
    "helperChat.listLabel": (gaps: { readonly name: string }) => "Unterhaltung mit " + gaps.name,
    "helperChat.speaker": (gaps: { readonly name: string }) => gaps.name + ":",
    "helperChat.you": "Du",
    "legalLinks.name": "Rechtliches",
    "turnState.notEnabled": "Nicht freigeschaltet",
    "turnState.busy": "Gerade ausgelastet",
    "turnState.budgetSpent": "Budget aufgebraucht",
    "turnState.unavailable": "Gerade gestört",
    "aiMark.label": "AI",
    "aiMark.keeps": (count: number) => ({
        zero: "merkt sich " + numberFormat.format(count) + " Tage",
        one: "merkt sich " + numberFormat.format(count) + " Tag",
        two: "merkt sich " + numberFormat.format(count) + " Tage",
        few: "merkt sich " + numberFormat.format(count) + " Tage",
        many: "merkt sich " + numberFormat.format(count) + " Tage",
        other: "merkt sich " + numberFormat.format(count) + " Tage",
    })[pluralRules.select(count)],
    "seatRefusal.notKnownYes": ["Hier ist ein Agent dabei. Du kannst dazukommen, sobald du ", { marker: "switch", text: "in deinem Konto" }, " Ja zu Agenten gesagt hast."] as readonly (string | { readonly marker: "switch"; readonly text: string })[],
    "seatRefusal.agentsUnavailable": "Agenten sind gerade nicht verfügbar, darum kannst du hier nicht dazukommen. Versuch es gleich noch einmal.",
};
export type Key = keyof Words;
