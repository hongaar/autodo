"""The voice check of the app's text catalogues (LNG-002, LNG-008 to LNG-010).

Every folder under ``frontend/src`` with text has ``texts/en.json`` and ``texts/nl.json``: flat
maps of keys to strings, both with the same keys and placeholders. This module reads them
statically and reports texts that break the voice of ``docs/ui.md``, keys or catalogues missing
in one language, and a key a screen uses that no catalogue has. Keys under ``reply.`` are the
person's own words on a button ("This isn't for me").
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import cast

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend" / "src"
SHARED = FRONTEND / "texts"
LANGUAGES = ("en", "nl")
BACK_OFFICE = frozenset({"office", "settings"})

WEATHER = {
    "weather.clear": "All clear.",
    "weather.mostly_clear": "Mostly clear.",
    "weather.cloudy": "Clouding over.",
    "weather.rain": "Rain today.",
    "weather.fog": "Foggy.",
}
WEATHER_WORDS = re.compile(
    r"\b(all clear|mostly clear|clouding over|rain today|foggy|storms?|thunder|lightning|umbrellas?"
    r"|helder|overwegend helder|het trekt dicht|regen vandaag|mistig|onweer|bliksem|paraplu)\b",
    re.IGNORECASE,
)

PLACEHOLDER = re.compile(r"\{[a-z_]+\}")
PERSON_AS_ME = {
    "en": re.compile(r"\b(me|my|mine|myself)\b", re.IGNORECASE),
    "nl": re.compile(r"\b(me|mij|mijn|mezelf|mijzelf)\b", re.IGNORECASE),
}
SPEAKER_I = {"en": re.compile(r"\bI('m|'ve|'ll|'d)?\b"), "nl": re.compile(r"\b[Ii]k\b")}
REPLY = "reply."
THIRD_PERSON = re.compile(
    r"\bthe assistant\b|\bde assistent\b|\bautodo\s+\w+s\b"
    r"|^(asks|acts|does|files|sorts|reads|knows)\b",
    re.IGNORECASE,
)
EMOJI = re.compile("[\U0001f000-\U0001faff☀-⛿✀-➿️]")
MACHINE_WORDS = {
    "en": re.compile(
        r"\b(proposals?|autonomy|autonomous\w*|models?|tasks?|scopes?|workloads?|redactions?|tokens?)\b",
        re.IGNORECASE,
    ),
    "nl": re.compile(
        r"\b(voorstel(len)?|autonomie|autonoom|model(len)?|taak|taken|scopes?|workloads?|redactie|tokens?)\b",
        re.IGNORECASE,
    ),
}
MAIL_SORTS = re.compile(r"\b(noise|fyi|ruis|action mails?|actiemails?)\b", re.IGNORECASE)
KEY_TERMS = {
    "en": (
        (r"filed", "put away"),
        (r"(?<!ID )cards?", "todo"),
        (r"dropped", "removed"),
        (r"online storage", "cloud storage"),
        (r"masked", "hidden"),
    ),
    "nl": (
        (r"weggelegd", "opgeborgen"),
        (r"bonnetjes?", "Opgeborgen, the page"),
        (r"(?<!ID-)kaart(en)?", "todo"),
        (r"laten vallen", "verwijderd"),
        (r"online opslag", "cloudopslag"),
        (r"gemaskeerd", "verborgen"),
    ),
}
"""Other words for a thing that has one name in the app, and that name (LNG-014)."""
SCOPE = re.compile(r"\bscopes?\b", re.IGNORECASE)
VAGUE = {
    "en": re.compile(r"\b(some|a few|soon)\b", re.IGNORECASE),
    "nl": re.compile(r"\b(een paar|enkele|sommige|binnenkort)\b", re.IGNORECASE),
}

NO_DUTCH_FILE = "no Dutch catalogue next to the English one"
NO_ENGLISH_FILE = "no English catalogue next to the Dutch one"
NO_ENGLISH = "Dutch key without an English text"
NO_DUTCH = "English key without a Dutch text"
OTHER_PLACEHOLDERS = "Dutch placeholders differ from the English ones"
NO_TEXT = "no catalogue has a text for this key"
USED_KEY = re.compile(r'\bt\(\s*"([^"]+)"')


@dataclass(frozen=True)
class Problem:
    path: Path
    key: str
    reason: str

    def __str__(self) -> str:
        where = self.path.relative_to(ROOT) if self.path.is_relative_to(ROOT) else self.path
        return f"{where}: {self.key}: {self.reason}"


def catalogues(root: Path = FRONTEND) -> list[Path]:
    """Every catalogue under ``root``, sorted."""
    return sorted(
        p
        for lang in LANGUAGES
        for p in root.rglob(f"texts/{lang}.json")
        if "node_modules" not in p.parts
    )


def is_back_office(path: Path) -> bool:
    parts = path.parts
    return any(parts[i] == "screens" and parts[i + 1] in BACK_OFFICE for i in range(len(parts) - 1))


def is_label(text: str) -> bool:
    return not text.rstrip().endswith((".", "?", ":", "…"))


def load(path: Path) -> tuple[dict[str, str] | None, list[Problem]]:
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return None, [Problem(path, "-", f"not readable as JSON ({error})")]
    if not isinstance(data, dict):
        return None, [Problem(path, "-", "not a flat map of keys to strings")]
    texts: dict[str, str] = {}
    for key, text in cast("dict[object, object]", data).items():
        if not isinstance(key, str) or not isinstance(text, str):
            return None, [Problem(path, "-", "not a flat map of keys to strings")]
        texts[key] = text
    return texts, []


def text_problems(
    path: Path, key: str, text: str, *, daily: bool, shared: bool = False
) -> list[Problem]:
    language = path.stem
    plain = PLACEHOLDER.sub("", text)
    found: list[str] = []
    if (
        is_label(plain)
        and PERSON_AS_ME[language].search(plain)
        and not SPEAKER_I[language].search(plain)
        and not key.startswith(REPLY)
    ):
        found.append('a label calls the person "me" or "my"; say "you" or "your"')
    if THIRD_PERSON.search(plain):
        found.append('autodo speaks of itself in the third person; say "I"')
    if "!" in plain:
        found.append("no exclamation marks")
    if EMOJI.search(plain):
        found.append("no emoji")
    if daily and (match := MACHINE_WORDS[language].search(plain)):
        found.append(f'machine word "{match.group(0)}" on a daily screen')
    elif SCOPE.search(plain):
        found.append('the word "scope"; say "area"')
    if match := MAIL_SORTS.search(plain):
        found.append(f'"{match.group(0)}" for mail; say "Needs you", "For reading" or "put away"')
    for other, name in KEY_TERMS[language]:
        if match := re.search(rf"\b{other}\b", plain, re.IGNORECASE):
            found.append(f'"{match.group(0)}" is another word for "{name}"; use that')
    if daily and (match := VAGUE[language].search(plain)):
        found.append(f'vague amount "{match.group(0)}"; give the number, date or name')
    if not (shared and key in WEATHER) and (match := WEATHER_WORDS.search(plain)):
        found.append(f'weather word "{match.group(0)}" outside the state headline')
    return [Problem(path, key, reason) for reason in found]


def check(root: Path = FRONTEND) -> list[Problem]:
    """All problems in the catalogues under ``root``."""
    problems: list[Problem] = []
    loaded: dict[Path, dict[str, str]] = {}
    for path in catalogues(root):
        data, found = load(path)
        problems += found
        if data is None:
            continue
        loaded[path] = data
        daily = not is_back_office(path)
        for key, text in data.items():
            problems += text_problems(
                path, key, text, daily=daily, shared=path.parent == root / "texts"
            )
    for path, english in loaded.items():
        if path.name != "en.json":
            continue
        dutch_path = path.with_name("nl.json")
        if not dutch_path.is_file():
            problems.append(Problem(dutch_path, "-", NO_DUTCH_FILE))
            continue
        problems += language_problems(path, english, dutch_path, loaded.get(dutch_path))
    for path in loaded:
        if path.name == "nl.json" and not path.with_name("en.json").is_file():
            problems.append(Problem(path, "-", NO_ENGLISH_FILE))
    english = {k for path, data in loaded.items() if path.name == "en.json" for k in data}
    return problems + used_key_problems(root, english)


def sources(root: Path = FRONTEND) -> list[Path]:
    """The screens' code under ``root``: every .ts and .tsx file but tests."""
    return sorted(
        p
        for suffix in ("*.ts", "*.tsx")
        for p in root.rglob(suffix)
        if "node_modules" not in p.parts and "test" not in p.parts and ".test." not in p.name
    )


def used_key_problems(root: Path, english: set[str]) -> list[Problem]:
    """Every literal key a screen passes to ``t()`` has a text (LNG-002.a), as it is or as the
    ``.one``/``.other`` pair of a count."""
    problems: list[Problem] = []
    for path in sources(root):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for key in USED_KEY.findall(line):
                if key not in english and f"{key}.other" not in english:
                    problems.append(Problem(path, f"line {number}: {key}", NO_TEXT))
    return problems


def language_problems(
    en_path: Path, english: dict[str, str], nl_path: Path, dutch: dict[str, str] | None
) -> list[Problem]:
    """Both languages of one folder hold the same keys, with the same placeholders (LNG-008.d/e)."""
    if dutch is None:
        return []
    problems = [Problem(nl_path, key, NO_ENGLISH) for key in dutch if key not in english]
    for key, text in english.items():
        found = dutch.get(key)
        if found is None or not found.strip():
            problems.append(Problem(en_path, key, NO_DUTCH))
        elif set(PLACEHOLDER.findall(found)) != set(PLACEHOLDER.findall(text)):
            problems.append(Problem(nl_path, key, OTHER_PLACEHOLDERS))
    return problems
