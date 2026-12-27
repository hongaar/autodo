"""ID papers that run out: their well-known keys and the machine-readable lines of a scan (IDD).

A passport, an ID card and a driving licence each have a date they run out, with a deadline rule,
and a number, an identifier that never reaches a model (IDD-001, SBJ-004). A scan of a passport or
ID card holds machine-readable lines (ICAO 9303: two lines of 44 characters, or three of 30) that
are read here, on this computer, only when every check digit passes (IDD-002). Every such line is
taken out of a paper's text before it goes to any model (IDD-003).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from autodo.core.assistant.keys import FactKey, ValueType

PASSPORT = "passport"
ID_CARD = "id_card"
DRIVING_LICENCE = "driving_licence"
PAPERS = (PASSPORT, ID_CARD, DRIVING_LICENCE)
LEAD_DAYS = 120
"""How far ahead a paper's card comes on Today: renewing takes weeks, travel wants months left."""
RENEW = {
    PASSPORT: "Renew passport",
    ID_CARD: "Renew ID card",
    DRIVING_LICENCE: "Renew driving licence",
}
NUMBER = {
    PASSPORT: "Passport number",
    ID_CARD: "ID card number",
    DRIVING_LICENCE: "Driving licence number",
}
RENEW_NL = {
    PASSPORT: "Paspoort vernieuwen",
    ID_CARD: "ID-kaart vernieuwen",
    DRIVING_LICENCE: "Rijbewijs vernieuwen",
}
NUMBER_NL = {
    PASSPORT: "Paspoortnummer",
    ID_CARD: "ID-kaartnummer",
    DRIVING_LICENCE: "Rijbewijsnummer",
}
MODULE = "identity"


def expiry_key(paper: str) -> str:
    return f"id_document.{paper}.expiry"


def number_key(paper: str) -> str:
    return f"id_document.{paper}.number"


ID_KEYS: tuple[FactKey, ...] = tuple(
    k
    for paper in PAPERS
    for k in (
        FactKey(
            expiry_key(paper),
            ValueType.DATE,
            lead_days=LEAD_DAYS,
            module=MODULE,
            label=RENEW[paper],
            dutch=RENEW_NL[paper],
        ),
        FactKey(
            number_key(paper),
            ValueType.IDENTIFIER,
            sensitive=True,
            identifying=True,
            redacted=True,
            module=MODULE,
            label=NUMBER[paper],
            dutch=NUMBER_NL[paper],
        ),
    )
)


def paper_of(key: str) -> tuple[str, str] | None:
    """``id_document.passport.expiry`` → ``("passport", "expiry")``; ``None`` for other keys."""
    parts = key.split(".")
    if len(parts) == 3 and parts[0] == "id_document" and parts[1] in PAPERS:
        return parts[1], parts[2]
    return None


def masked(number: str) -> str:
    """The number's last two characters, all a screen shows until asked (CFG-040)."""
    return number[-2:]


# ── the machine-readable lines (IDD-002, IDD-003) ───────────────────────────
ZONE_CHARS = re.compile(r"^[A-Z0-9<]+$")
WEIGHTS = (7, 3, 1)


@dataclass(frozen=True, slots=True)
class Reading:
    """What the machine-readable lines of a passport or ID card say."""

    paper: str
    number: str
    expiry: date
    surname: str
    given: str

    @property
    def name(self) -> str:
        """The holder's given names and surname, as people write them: ``Noor Visser``."""
        return " ".join(w.capitalize() for w in f"{self.given} {self.surname}".split())

    @property
    def first_name(self) -> str:
        first = self.given.split()
        return first[0].capitalize() if first else ""


def _value(ch: str) -> int:
    if ch.isdigit():
        return int(ch)
    if "A" <= ch <= "Z":
        return ord(ch) - ord("A") + 10
    return 0


def check_digit(text: str) -> str:
    """The ICAO 9303 check digit of ``text``: weights 7, 3, 1; letters 10 to 35; ``<`` is 0."""
    return str(sum(_value(ch) * WEIGHTS[i % 3] for i, ch in enumerate(text)) % 10)


def _expiry(yymmdd: str) -> date | None:
    try:
        return date(2000 + int(yymmdd[0:2]), int(yymmdd[2:4]), int(yymmdd[4:6]))
    except ValueError:
        return None


def _names(field: str) -> tuple[str, str]:
    surname, _, given = field.strip("<").partition("<<")
    return surname.replace("<", " ").strip(), given.replace("<", " ").strip()


def _zone_lines(text: str) -> list[str]:
    """Every line of ``text`` without its spaces, as OCR may add them."""
    return [re.sub(r"\s+", "", line).upper() for line in text.splitlines()]


def _is_zone_line(line: str) -> bool:
    return len(line) in (30, 44) and "<" in line and ZONE_CHARS.match(line) is not None


def _td3(a: str, b: str) -> Reading | None:
    """A passport: two lines of 44 characters."""
    if len(a) != 44 or len(b) != 44 or not a.startswith("P"):
        return None
    number, expiry = b[0:9], b[21:27]
    if check_digit(number) != b[9] or check_digit(expiry) != b[27]:
        return None
    if check_digit(b[0:10] + b[13:20] + b[21:43]) != b[43]:
        return None
    when = _expiry(expiry)
    if when is None:
        return None
    surname, given = _names(a[5:44])
    return Reading(PASSPORT, number.strip("<"), when, surname, given)


def _td1(a: str, b: str, c: str) -> Reading | None:
    """An ID card: three lines of 30 characters."""
    if any(len(x) != 30 for x in (a, b, c)) or a[0] not in "IAC":
        return None
    number, expiry = a[5:14], b[8:14]
    if check_digit(number) != a[14] or check_digit(expiry) != b[14]:
        return None
    if check_digit(a[5:30] + b[0:7] + b[8:15] + b[18:29]) != b[29]:
        return None
    when = _expiry(expiry)
    if when is None:
        return None
    surname, given = _names(c)
    return Reading(ID_CARD, number.strip("<"), when, surname, given)


def read_zone(text: str) -> Reading | None:
    """The first passport or ID card zone in ``text`` whose check digits all pass (IDD-002)."""
    lines = [x for x in _zone_lines(text) if x]
    for i in range(len(lines)):
        found = _td3(*lines[i : i + 2]) if i + 1 < len(lines) else None
        if found is None and i + 2 < len(lines):
            found = _td1(*lines[i : i + 3])
        if found is not None:
            return found
    return None


def strip_zones(text: str) -> str:
    """``text`` without any machine-readable line, whether its check digits pass or not
    (IDD-003)."""
    kept = [
        line for line in text.splitlines() if not _is_zone_line(re.sub(r"\s+", "", line).upper())
    ]
    return "\n".join(kept)
