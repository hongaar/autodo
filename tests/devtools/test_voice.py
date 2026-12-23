"""The voice of the app's text catalogues (LNG-002, LNG-008 to LNG-010, UIX-020)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.voice import (
    FRONTEND,
    NO_DUTCH,
    NO_DUTCH_FILE,
    NO_ENGLISH_FILE,
    NO_TEXT,
    OTHER_PLACEHOLDERS,
    SCOPE,
    SHARED,
    WEATHER,
    catalogues,
    check,
    load,
)


def write(root: Path, folder: str, texts: dict[str, str], language: str = "en") -> Path:
    path = root / folder / "texts" / f"{language}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(texts), encoding="utf-8")
    return path


def refused(root: Path) -> dict[tuple[str, str], list[str]]:
    """The voice problems; a folder written in one language only is not counted against it."""
    found: dict[tuple[str, str], list[str]] = {}
    for problem in check(root):
        if problem.reason in (NO_DUTCH_FILE, NO_ENGLISH_FILE):
            continue
        found.setdefault((problem.path.relative_to(root).as_posix(), problem.key), []).append(
            problem.reason
        )
    return found


@pytest.mark.spec("LNG-008.a")
def test_a_label_in_the_persons_voice_is_refused(tmp_path: Path) -> None:
    path = write(
        tmp_path,
        "texts",
        {
            "a.ask_me": "Ask me first",
            "a.my_app": "Open my mail app",
            "a.ask": "I always ask first",
            "a.own": "How much I do on my own",
            "a.tell": "Tell me when it is done.",
            "reply.not_for_me": "This isn't for me",
        },
    )
    found = refused(tmp_path)
    assert set(found) == {("texts/texts/en.json", "a.ask_me"), ("texts/texts/en.json", "a.my_app")}
    assert all("me" in reason for reasons in found.values() for reason in reasons)
    assert str(next(p for p in check(tmp_path) if p.key == "a.ask_me")).endswith(
        f'{path}: a.ask_me: a label calls the person "me" or "my"; say "you" or "your"'
    )


@pytest.mark.spec("LNG-008.b")
def test_third_person_and_shouting_are_refused(tmp_path: Path) -> None:
    write(
        tmp_path,
        "screens/mail",
        {
            "a.assistant": "The assistant sorted it.",
            "a.autodo": "autodo asks first",
            "a.asks": "Asks first",
            "a.shout": "Done!",
            "a.emoji": "Sorted \U0001f4c1",
            "a.fine": "I sorted it.",
        },
    )
    keys = {key for _, key in refused(tmp_path)}
    assert keys == {"a.assistant", "a.autodo", "a.asks", "a.shout", "a.emoji"}


@pytest.mark.spec("LNG-008.c")
def test_the_frontends_own_catalogues_pass() -> None:
    assert (SHARED / "en.json").is_file()
    problems = check()
    assert not problems, "\n".join(str(p) for p in problems[:50])


@pytest.mark.spec("LNG-008.d")
def test_dutch_keys_follow_english_keys(tmp_path: Path) -> None:
    write(tmp_path, "screens/papers", {"a.both": "Papers"})
    write(
        tmp_path,
        "screens/papers",
        {"a.both": "Papieren", "a.only_dutch": "Alleen Nederlands"},
        "nl",
    )
    bad = tmp_path / "screens" / "money" / "texts" / "en.json"
    bad.parent.mkdir(parents=True)
    bad.write_text(json.dumps({"a.nested": {"b": "Money"}}), encoding="utf-8")
    found = refused(tmp_path)
    assert set(found) == {
        ("screens/papers/texts/nl.json", "a.only_dutch"),
        ("screens/money/texts/en.json", "-"),
    }
    assert load(bad)[0] is None


@pytest.mark.spec("LNG-008.e")
def test_both_languages_are_complete(tmp_path: Path) -> None:
    write(tmp_path, "screens/mail", {"a.both": "Mail", "a.missing": "Read it", "a.blank": "Later"})
    write(tmp_path, "screens/mail", {"a.both": "Mail", "a.blank": " "}, "nl")
    write(tmp_path, "screens/money", {"a.count": "{count} payments", "a.fine": "{name} paid."})
    write(
        tmp_path,
        "screens/money",
        {"a.count": "{aantal} betalingen", "a.fine": "{name} betaald."},
        "nl",
    )
    write(tmp_path, "screens/papers", {"a.only_english": "Papers"})
    write(tmp_path, "screens/today", {"a.only_dutch": "Vandaag"}, "nl")
    found = {(p.path.relative_to(tmp_path).as_posix(), p.key, p.reason) for p in check(tmp_path)}
    assert found == {
        ("screens/mail/texts/en.json", "a.missing", NO_DUTCH),
        ("screens/mail/texts/en.json", "a.blank", NO_DUTCH),
        ("screens/money/texts/nl.json", "a.count", OTHER_PLACEHOLDERS),
        ("screens/papers/texts/nl.json", "-", NO_DUTCH_FILE),
        ("screens/today/texts/nl.json", "-", NO_ENGLISH_FILE),
    }


@pytest.mark.spec("LNG-008.f")
def test_a_dutch_label_in_the_persons_voice_is_refused(tmp_path: Path) -> None:
    write(tmp_path, "texts", {"a.ask": "Ask first", "a.own": "How much I do on my own"})
    write(
        tmp_path,
        "texts",
        {"a.ask": "Vraag het mij eerst", "a.own": "Hoeveel ik zelf doe met mijn tijd"},
        "nl",
    )
    assert set(refused(tmp_path)) == {("texts/texts/nl.json", "a.ask")}


@pytest.mark.spec("LNG-009.a")
def test_machine_words_stay_in_the_back_office(tmp_path: Path) -> None:
    write(tmp_path, "screens/mail", {"a.proposal": "I made a proposal."})
    write(tmp_path, "screens/office", {"a.model": "Which AI model I use."})
    write(tmp_path, "screens/settings", {"a.scope": "Pick a scope."})
    write(tmp_path, "screens/today", {"a.taken": "Ik heb een taak gemaakt."}, "nl")
    found = refused(tmp_path)
    assert set(found) == {
        ("screens/mail/texts/en.json", "a.proposal"),
        ("screens/settings/texts/en.json", "a.scope"),
        ("screens/today/texts/nl.json", "a.taken"),
    }


@pytest.mark.spec("LNG-009.b")
def test_vague_amounts_are_refused(tmp_path: Path) -> None:
    write(
        tmp_path,
        "screens/today",
        {
            "a.some": "I filed some mails.",
            "a.few": "A few things need you.",
            "a.soon": "Due soon.",
            "a.ok": "Due Friday.",
        },
    )
    assert {key for _, key in refused(tmp_path)} == {"a.some", "a.few", "a.soon"}


@pytest.mark.spec("LNG-013.a")
def test_mail_goes_by_the_names_of_the_mail_page(tmp_path: Path) -> None:
    write(tmp_path, "screens/office", {"a.noise": "Mail that is noise goes to", "a.ok": "Put away"})
    write(tmp_path, "screens/today", {"a.fyi": "Hij is fyi.", "a.ruis": "Weg als ruis."}, "nl")
    assert {key for _, key in refused(tmp_path)} == {"a.noise", "a.fyi", "a.ruis"}
    assert not [p for p in check() if "for mail; say" in p.reason]


@pytest.mark.spec("LNG-014.a")
def test_one_word_for_one_thing(tmp_path: Path) -> None:
    write(
        tmp_path,
        "screens/today",
        {"a.filed": "I filed it.", "a.card": "A card.", "a.id": "ID card"},
    )
    write(tmp_path, "screens/mail", {"b.away": "Weggelegd.", "b.slip": "Op het bonnetje."}, "nl")
    assert {key for _, key in refused(tmp_path)} == {"a.filed", "a.card", "b.away", "b.slip"}
    assert not [p for p in check() if "is another word for" in p.reason]


@pytest.mark.spec("LNG-010.a")
def test_the_weather_scale_is_fixed() -> None:
    texts, problems = load(SHARED / "en.json")
    assert not problems and texts is not None
    assert {key: text for key, text in texts.items() if key.startswith("weather.")} == WEATHER
    assert WEATHER == {
        "weather.clear": "All clear.",
        "weather.mostly_clear": "Mostly clear.",
        "weather.cloudy": "Clouding over.",
        "weather.rain": "Rain today.",
        "weather.fog": "Foggy.",
    }


@pytest.mark.spec("LNG-010.b")
def test_weather_stays_in_the_headline(tmp_path: Path) -> None:
    write(
        tmp_path,
        "screens/money",
        {"a.rain": "Rain today on your account.", "a.storm": "Storm warning."},
    )
    assert {key for _, key in refused(tmp_path)} == {"a.rain", "a.storm"}


@pytest.mark.spec("LNG-002.a")
def test_every_text_comes_from_the_table(tmp_path: Path) -> None:
    texts = {
        "mail.title": "Mail",
        "mail.count.one": "{count} mail",
        "mail.count.other": "{count} mails",
    }
    write(tmp_path, "screens/mail", texts)
    write(tmp_path, "screens/mail", texts | {"mail.title": ""}, "nl")
    screen = tmp_path / "screens" / "mail" / "Mail.tsx"
    screen.write_text(
        'const a = t("mail.title");\n'
        'const b = t("mail.count", { count: 2 });\n'
        'const c = t("mail.gone");\n',
        encoding="utf-8",
    )
    found = {(p.path.name, p.key, p.reason) for p in check(tmp_path)}
    assert found == {
        ("Mail.tsx", "line 3: mail.gone", NO_TEXT),
        ("en.json", "mail.title", NO_DUTCH),
    }
    assert [p for p in check() if p.reason == NO_TEXT] == []


@pytest.mark.spec("UIX-020.a")
def test_no_text_says_scope() -> None:
    found = [
        f"{path.relative_to(FRONTEND)}: {key}"
        for path in catalogues()
        for key, text in (load(path)[0] or {}).items()
        if SCOPE.search(text)
    ]
    assert catalogues() and found == []
