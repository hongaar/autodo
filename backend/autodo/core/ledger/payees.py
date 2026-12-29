"""Who a transaction was really with, from what the bank says (LED-031).

Banks leave the name out for card payments, some give the account's own IBAN as the other side, and
a payment through a payment service names the service instead of the shop. The transaction keeps
what the bank gave (LED-011); this reads the payee from it each time, so a better rule also counts
for payments imported before. Pure text rules, no model and no IO. A description that isn't
understood never replaces a name the bank gave.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

NAME_MAX = 40
"""A payee read from a description is cut to this many characters, at a word."""

_SERVICE = (
    r"(?:buckaroo|mollie|adyen|stripe|multisafepay|pay\.nl|tintel|paypal|worldline|icepay|"
    r"ingenico|ogone|sisow|klarna|cm\.com|cm payments|digiwallet|mangopay|gocardless|twikey|"
    r"online payment platform|worldpay|checkout\.com)"
)
_IS_SERVICE = re.compile(rf"(?<!\w){_SERVICE}(?!\w)", re.IGNORECASE)
_VIA = re.compile(
    rf"^(?P<shop>.+?)\s+(?:via|by)\s+(?:stichting\s+)?{_SERVICE}(?!\w)", re.IGNORECASE
)
_TERMINAL = re.compile(r"^(?P<shop>.+?)\s+-\s+(?:.+\s+-\s+)?Terminal\s+\S+", re.IGNORECASE)
_BEA = re.compile(
    r"^(?:BEA|eCom|GEA),?\s+(?:Betaalpas|Apple Pay|Google Pay)\s+(?P<shop>.+?),\s*PAS\s?\d+",
    re.IGNORECASE,
)
_ISSUED_BY = re.compile(
    r"^(?:CARD-\d+\s+)?Card transaction of [\d.,]+ [A-Z]{3} issued by (?P<shop>.+)$",
    re.IGNORECASE,
)
_TOWN_MAX = 13
"""Card networks cut the town of a card payment to this many characters."""
_COMPANY = frozenset(("BV", "NV", "SL", "SLU", "SA", "AG", "AB", "AS", "SRL", "LTD", "LLC", "GMBH"))
"""Company forms: capitals that belong to the name, not to the town."""
_READER = re.compile(
    r"^(?:BCK|CCV|SUMUP|SQ|ZTL|PAYPAL|PP|IZ|NYX|WL|PAY\.nl)\s*\*\s*", re.IGNORECASE
)
"""What a card reader's supplier puts before the shop's name."""
_STORE_NUMBER = re.compile(r"^[A-Za-z]{0,3}\d{3,}$")
_BOUGHT = re.compile(
    r"\b(?:aankoop|bestelling|abonnement|purchase|order)\s+(?:bij|at|from)\s+(?P<shop>[^,;:]+)",
    re.IGNORECASE,
)
_BEFORE_COLON = re.compile(r"^(?P<shop>[^:]+):(?:\s|$)")
_LABELS = frozenset(
    (
        "omschrijving",
        "naam",
        "kenmerk",
        "betalingskenmerk",
        "betaling",
        "order",
        "ordernummer",
        "bestelling",
        "factuur",
        "factuurnummer",
        "factuurnr",
        "invoice",
        "ref",
        "referentie",
        "reference",
        "iban",
        "bic",
        "incassant",
        "machtiging",
        "machtigingskenmerk",
        "mandate",
        "datum",
        "date",
        "klantnummer",
        "klantnr",
        "customer",
        "description",
        "name",
        "id",
        "transactie",
        "transaction",
        "payment",
        "nota",
        "notanummer",
    )
)
"""Words that say what comes after them, so they are never a payee."""


@dataclass(frozen=True, slots=True)
class Payee:
    name: str | None
    iban: str | None
    """The payee's own account; ``None`` when the bank gave none or gave another party's."""


def _is_reference(token: str) -> bool:
    """A mandate, creditor or payment reference: letters and digits that name nobody."""
    digits = sum(c.isdigit() for c in token)
    if re.fullmatch(r"[0-9a-f-]{8,}", token) and digits >= 2:
        return True
    return re.fullmatch(r"[A-Z0-9._/-]{6,}", token) is not None and digits >= 3


def _said(description: str) -> str:
    """The description without the references it starts with."""
    tokens = description.split()
    while tokens and (_is_reference(tokens[0]) or not any(c.isalnum() for c in tokens[0])):
        tokens.pop(0)
    return " ".join(tokens)


def _name(raw: str) -> str | None:
    """``raw`` when it can be a name: it has letters and doesn't start with a label."""
    words = raw.split()
    if not words or sum(c.isalpha() for c in raw) < 3 or words[0].startswith("/"):
        return None
    if words[0].casefold().strip(".:") in _LABELS:
        return None
    kept = ""
    for word in words:
        if kept and len(kept) + 1 + len(word) > NAME_MAX:
            break
        kept = f"{kept} {word}".strip()
    return kept[:NAME_MAX].rstrip(" ,;:-") or None


def _shop(raw: str) -> str | None:
    """A shop as a card reader names it, without the reader's prefix and store numbers."""
    bare = _READER.sub("", raw.strip())
    words = [w for w in bare.split() if not _STORE_NUMBER.match(w)]
    return _name(" ".join(words)) or _name(bare)


def _without_town(raw: str) -> str:
    """``raw`` without the town in capitals after it, as in ``Example Market EXAMPLETOWN``. A name
    all in capitals stays whole, since nothing tells where the town starts."""
    words = raw.split()
    start = len(words)
    while start > 1 and words[start - 1].isupper():
        if len(" ".join(words[start - 1 :])) > _TOWN_MAX:
            break
        start -= 1
    while start < len(words) and words[start] in _COMPANY:
        start += 1
    shop = words[:start]
    return raw if all(w.isupper() for w in shop) else " ".join(shop)


def card_shop(description: str) -> str | None:
    """The shop of a card payment, or ``None`` when the description isn't one."""
    text = " ".join(description.split())
    issued = _ISSUED_BY.match(text)
    if issued is not None:
        return _shop(_without_town(issued.group("shop")))
    found = _TERMINAL.match(text) or _BEA.match(text)
    return None if found is None else _shop(found.group("shop").split(" - ")[0])


def _through(name: str, description: str) -> str | None:
    """Who was paid through a payment service, or ``None`` when that can't be told."""
    via = _VIA.match(name)
    if via is not None:
        return _name(via.group("shop"))
    said = _said(description)
    colon = _BEFORE_COLON.match(said)
    if colon is not None and len(colon.group("shop")) <= NAME_MAX:
        shop = _name(colon.group("shop"))
        if shop is not None:
            return shop
    bought = _BOUGHT.search(said)
    return None if bought is None else _name(bought.group("shop").split(" - ")[0])


def payee(
    name: str | None,
    iban: str | None,
    description: str,
    own_iban: str,
    own_iban_shared: bool = False,
) -> Payee:
    """Who a transaction was with. ``own_iban`` is that of the account it is on, and
    ``own_iban_shared`` whether another account has it too, in another currency: only then can
    money really go from an IBAN to itself."""
    given = " ".join((name or "").split())
    card = None if given else card_shop(description)
    if iban == own_iban and (card is not None or not own_iban_shared):
        iban = None
    if card is not None:
        return Payee(card, iban)
    if not given:
        return Payee(_name(_said(description).split(" - ")[0]), iban)
    if _IS_SERVICE.search(given):
        shop = _through(given, description)
        if shop is not None:
            return Payee(shop, None)
    return Payee(given, iban)
