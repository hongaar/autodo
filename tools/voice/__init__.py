"""The voice check of the new frontend's text catalogues (LNG-008 to LNG-010).

Every folder under ``frontend/src`` with text has ``texts/en.json`` and ``texts/nl.json``: flat
maps of keys to strings. This module reads them statically and reports texts that break the voice of
``docs/ui.md``. Keys under ``reply.`` are the person's own words on a button ("This isn't for me").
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
PERSON_AS_ME = re.compile(r"\b(me|my|mine|myself)\b", re.IGNORECASE)
SPEAKER_I = re.compile(r"\bI('m|'ve|'ll|'d)?\b")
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
SCOPE = re.compile(r"\bscopes?\b", re.IGNORECASE)
VAGUE = {
    "en": re.compile(r"\b(some|a few|soon)\b", re.IGNORECASE),
    "nl": re.compile(r"\b(een paar|enkele|sommige|binnenkort)\b", re.IGNORECASE),
}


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
        and PERSON_AS_ME.search(plain)
        and not SPEAKER_I.search(plain)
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
    for path, data in loaded.items():
        if path.name != "nl.json":
            continue
        english = loaded.get(path.with_name("en.json"), {})
        problems += [
            Problem(path, key, "Dutch key without an English text")
            for key in data
            if key not in english
        ]
    return problems
