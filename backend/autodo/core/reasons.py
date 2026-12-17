"""The reasons autodo itself gives on its actions, in the person's language.

They show on Today's cards, so they are plain words that name no tool, category or internal
type. A model's own reason is already in the person's language and is used as it is; these are
the reasons autodo writes when there is none. Mail's own reasons are in
:data:`autodo.core.mail.triage.REASONS`.
"""

from __future__ import annotations

from datetime import date, datetime

REASONS: dict[str, dict[str, str]] = {
    "en": {
        "area.folders": "This area has no folders for papers yet.",
        "bank.fetched": "New payments from {bank}, fetched in the night.",
        "bank.ends": "Your permission for me to read {bank} ends on {date}.",
        "bank.renewed": "The connection to {bank} was renewed.",
        "chat.asked": "You asked for this in the chat.",
        "deadline.due": "“{title}” falls on {date}.",
        "deadline.changed": "“{title}” changed. It is now {value}.",
        "deadline.secret": "“{title}” has a new value.",
        "id.holder": "The scan of a {paper} names its holder.",
        "id.passport": "passport",
        "id.id_card": "ID card",
        "id.driving_licence": "driving licence",
        "inbox.new": "{name} came in as a new paper.",
        "inbox.kept": "{name} was in the Inbox folder. I keep it now.",
        "ledger.attachment": "The attachment {name} is a bank statement.",
        "memory.noticed": "I noticed this while reading.",
        "money.statement": "A bank statement came in.",
        "match.payments": "Some new payments have the amounts of open bills or receipts.",
        "match.paper": "A payment has the amount of this paper.",
        "copy.moved": "Moved in {where}.",
        "copy.removed": "Removed from {where}.",
        "copy.this_computer": "the papers folder on this computer",
        "subs.statement": "A new statement has payments that come back.",
        "subs.daily": "I found payments that come back.",
        "subs.found": "{name} is among the payments that come back.",
        "subs.rolled": "The contract of {name} runs on, so its dates moved on.",
        "subs.terms": "The paper {title} gives the terms.",
        "subs.monthly": "{title} is paid every month.",
        "undo.put_back": "You did this again after putting it back.",
        "vat.read": "The VAT lines come from the paper.",
        "warranty.bought": "This paper shows you bought {name}, a thing that lasts.",
        "warranty.manual": "This paper is the manual of {name}.",
    },
    "nl": {
        "area.folders": "Dit gebied heeft nog geen mappen voor papieren.",
        "bank.fetched": "Nieuwe betalingen van {bank}, vannacht opgehaald.",
        "bank.ends": "Je toestemming om {bank} te lezen loopt af op {date}.",
        "bank.renewed": "De koppeling met {bank} is vernieuwd.",
        "chat.asked": "Je vroeg hierom in de chat.",
        "deadline.due": "“{title}” valt op {date}.",
        "deadline.changed": "“{title}” is veranderd. Het is nu {value}.",
        "deadline.secret": "“{title}” heeft een nieuwe waarde.",
        "id.holder": "De scan van een {paper} noemt de houder.",
        "id.passport": "paspoort",
        "id.id_card": "ID-kaart",
        "id.driving_licence": "rijbewijs",
        "inbox.new": "{name} kwam binnen als nieuw papier.",
        "inbox.kept": "{name} stond in de Inbox-map. Ik bewaar het nu.",
        "ledger.attachment": "De bijlage {name} is een bankafschrift.",
        "memory.noticed": "Dit viel me op bij het lezen.",
        "money.statement": "Er kwam een bankafschrift binnen.",
        "match.payments": "Nieuwe betalingen hebben het bedrag van open rekeningen of bonnen.",
        "match.paper": "Een betaling heeft het bedrag van dit papier.",
        "copy.moved": "Verplaatst in {where}.",
        "copy.removed": "Weggehaald uit {where}.",
        "copy.this_computer": "de papierenmap op deze computer",
        "subs.statement": "Een nieuw afschrift heeft betalingen die terugkomen.",
        "subs.daily": "Ik vond betalingen die terugkomen.",
        "subs.found": "{name} zit tussen de betalingen die terugkomen.",
        "subs.rolled": "Het contract van {name} loopt door, dus de datums schuiven mee.",
        "subs.terms": "Het papier {title} noemt de voorwaarden.",
        "subs.monthly": "{title} wordt elke maand betaald.",
        "undo.put_back": "Je deed dit opnieuw nadat je het had teruggezet.",
        "vat.read": "De btw-regels komen uit het papier.",
        "warranty.bought": "Dit papier laat zien dat je {name} kocht, iets dat lang meegaat.",
        "warranty.manual": "Dit papier is de handleiding van {name}.",
    },
}

MONTHS_EN = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)
MONTHS_NL = (
    "januari",
    "februari",
    "maart",
    "april",
    "mei",
    "juni",
    "juli",
    "augustus",
    "september",
    "oktober",
    "november",
    "december",
)


def reason(key: str, language: str, **values: object) -> str:
    """One of :data:`REASONS` in ``language``, English when it has none. A date value is
    written out the way ``language`` writes dates."""
    words = REASONS.get(language, REASONS["en"])
    shown = {k: day(v, language) if isinstance(v, date) else v for k, v in values.items()}
    return words[key].format(**shown)


def then(first: str, key: str, language: str, **values: object) -> str:
    """``first`` (a model's reason) followed by one of :data:`REASONS`, as two sentences."""
    first = first.strip()
    if first and not first.endswith((".", "!", "?")):
        first += "."
    return f"{first} {reason(key, language, **values)}".strip()


def day(on: date | datetime | str | None, language: str) -> str:
    """``December 8, 2026`` in English, ``8 december 2026`` in Dutch; empty for ``None``. Text
    that is no date comes back as it is."""
    if on is None or on == "":
        return ""
    if isinstance(on, str):
        try:
            on = date.fromisoformat(on[:10])
        except ValueError:
            return on
    if isinstance(on, datetime):
        on = on.date()
    if language == "nl":
        return f"{on.day} {MONTHS_NL[on.month - 1]} {on.year}"
    return f"{MONTHS_EN[on.month - 1]} {on.day}, {on.year}"
