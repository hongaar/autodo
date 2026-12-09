"""The settings store through its API (SET-001 to SET-010). Synthetic only."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from autodo.adapters.web.api.contracts.settings import Checked, Saved, Settings, Text
from autodo.assistant import RAISE_AFTER
from autodo.core.settings import KEY
from autodo.settings import registered
from tests.fixtures.instance import PASSWORD
from tests.integration.web.conftest import ORIGIN, Site
from tests.integration.web_api.conftest import log_in, next_client

H = {"Origin": ORIGIN}


def events(site: Site) -> list[Any]:
    with site.instance.store.session() as session:
        return [e for e in session.list_events(0, 500) if e.kind == "setting"]


def settings(client: Any) -> dict[str, dict[str, Any]]:
    answer = client.get("/api/settings")
    assert answer.status_code == 200, answer.text
    return {s["key"]: s for s in Settings.model_validate(answer.json()).model_dump()["settings"]}


def put(client: Any, key: str, value: object) -> Any:
    return client.put(f"/api/settings/{key}", json={"value": value}, headers=H)


def text(client: Any) -> tuple[str, int]:
    found = Text.model_validate(client.get("/api/settings/text").json())
    return found.text, found.revision


def replace_line(written: str, key: str, line: str) -> str:
    return "\n".join(line if row.startswith(f"{key} =") else row for row in written.split("\n"))


def save(client: Any, written: str, revision: int) -> Any:
    return client.put("/api/settings/text", json={"text": written, "revision": revision}, headers=H)


def check(client: Any, written: str) -> Checked:
    answer = client.post("/api/settings/text/check", json={"text": written}, headers=H)
    assert answer.status_code == 200, answer.text
    return Checked.model_validate(answer.json())


# ── SET-001 ──────────────────────────────────────────────────────────────────
@pytest.mark.spec("SET-001.a")
def test_definitions_are_complete() -> None:
    from autodo.core.settings import Refused, accept

    keys = [e.definition.key for e in registered()]
    assert len(keys) == len(set(keys))
    for entry in registered():
        d = entry.definition
        assert KEY.match(d.key.replace("{area}", "household")), d.key
        assert d.kind and d.scope and d.group and d.name and d.help, d.key
        try:
            accepted = accept(d, list(d.default) if isinstance(d.default, tuple) else d.default)
        except Refused as refused:  # pragma: no cover - the assertion below names it
            pytest.fail(f"{d.key}: default refused with {refused.code}")
        assert accepted == d.default, d.key


@pytest.mark.spec("SET-001.b")
def test_the_api_describes_each_setting(app: Any) -> None:
    found = settings(app)
    mail = found["mail.check_minutes"]
    assert mail["kind"] == "number" and mail["value"] == 15 and mail["default"] == 15
    assert mail["low"] == 5 and mail["unit"] == "minutes" and mail["changed"] is False
    assert mail["scope"] == "instance" and mail["group"] == "Mail" and mail["restart"] is False
    assert found["computer.hostnames"]["restart"] is True
    assert found["look.night_shift"]["options"] == ["follow_device", "always", "never"]
    assert found["look.night_shift"]["scope"] == "user"
    assert found["you.name"]["value"] == "alex"


# ── SET-002 ──────────────────────────────────────────────────────────────────
@pytest.mark.spec("SET-002.a")
def test_reset(site: Site, app: Any) -> None:
    assert put(app, "mail.check_minutes", 30).json()["changed"] is True
    reset = app.delete("/api/settings/mail.check_minutes", headers=H)
    assert reset.status_code == 200
    assert reset.json()["value"] == 15 and reset.json()["changed"] is False
    assert settings(app)["mail.check_minutes"]["value"] == 15
    assert site.instance.mail.interval() == 15
    assert events(site)[0].summary == "alex set mail.check_minutes from 30 to 15"


@pytest.mark.spec("SET-002.b")
def test_back_to_the_default_by_hand(site: Site, app: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    from dataclasses import replace

    from autodo.settings import mail

    put(app, "mail.check_minutes", 30)
    assert put(app, "mail.check_minutes", "15").json()["changed"] is False
    entry = mail.SETTINGS[0]
    later = replace(entry, definition=replace(entry.definition, default=10))
    monkeypatch.setattr(mail, "SETTINGS", [later])
    registered.cache_clear()
    try:
        assert settings(app)["mail.check_minutes"]["value"] == 10
    finally:
        monkeypatch.undo()
        registered.cache_clear()


# ── SET-003 ──────────────────────────────────────────────────────────────────
@pytest.mark.spec("SET-003.a")
def test_out_of_range(app: Any) -> None:
    put(app, "trust.step_down_window", 7)
    answer = put(app, "mail.check_minutes", 2)
    assert answer.status_code == 422
    error = answer.json()["error"]
    assert error["code"] == "out_of_range"
    assert error["detail"] == {"low": 5, "high": 1440, "options": [], "kept": 15}
    assert settings(app)["mail.check_minutes"]["value"] == 15


@pytest.mark.spec("SET-003.b")
def test_the_old_rules_still_hold(site: Site, app: Any) -> None:
    before = (site.state / "instance.json").read_bytes()
    name = site.instance.instance_name()
    assert put(app, "computer.name", "").json()["error"]["code"] == "empty"
    assert put(app, "computer.name", "x" * 65).json()["error"]["code"] == "out_of_range"
    assert put(app, "computer.hostnames", ["not a host!"]).json()["error"]["code"] == "invalid"
    assert (site.state / "instance.json").read_bytes() == before
    assert site.instance.instance_name() == name
    assert events(site) == []


# ── SET-004 ──────────────────────────────────────────────────────────────────
@pytest.mark.spec("SET-004.a", "SET-009.b")
def test_one_entry_per_setting(site: Site, app: Any) -> None:
    written, revision = text(app)
    written = replace_line(written, "mail.check_minutes", "mail.check_minutes = 30")
    written = replace_line(written, "ai.hide_names", "ai.hide_names = off")
    answer = save(app, written, revision)
    assert answer.status_code == 200, answer.text
    assert Saved.model_validate(answer.json()) == Saved(changes=2, revision=revision + 1)
    assert [e.summary for e in reversed(events(site))] == [
        "alex set mail.check_minutes from 15 to 30",
        "alex set ai.hide_names from on to off",
    ]
    assert all(e.actor == "user:alex" for e in events(site))
    profile = site.instance.llm.all_tasks().profile
    assert profile is not None and profile.value == "identifiers"


# ── SET-005 ──────────────────────────────────────────────────────────────────
@pytest.mark.spec("SET-005.a")
def test_night_shift_is_per_user(site: Site, app: Any, built: Path) -> None:
    assert put(app, "look.night_shift", "always").status_code == 200
    sam = log_in(site, next_client(site, built), "sam")
    assert settings(app)["look.night_shift"]["value"] == "always"
    assert settings(sam)["look.night_shift"]["value"] == "follow_device"
    assert "look.night_shift = always" in text(app)[0]
    assert "look.night_shift = follow_device" in text(sam)[0]
    assert site.instance.theme("alex") == "dark" and site.instance.theme("sam") is None


# ── SET-006 ──────────────────────────────────────────────────────────────────
@pytest.mark.spec("SET-006.a")
def test_old_and_new_show_the_same_value(site: Site, app: Any) -> None:
    assert site.client("192.168.1.20").get("/login").status_code == 403
    assert put(app, "computer.lan", True).status_code == 200
    assert 'name="lan" checked' in app.get("/settings/computer").text
    assert site.instance.settings.lan is True
    assert site.client("192.168.1.20").get("/login").status_code == 200
    assert len(events(site)) == 1


def test_old_pages_values_show_in_the_store(site: Site, app: Any) -> None:
    site.instance.mail.set_interval("alex", "45")
    site.instance.assistant.set_number("alex", RAISE_AFTER, "12")
    site.instance.set_language("alex", "nl")
    found = settings(app)
    assert found["mail.check_minutes"]["value"] == 45
    assert found["trust.raise_after"]["value"] == 12
    assert found["you.language"]["value"] == "nl"


# ── SET-007 ──────────────────────────────────────────────────────────────────
@pytest.mark.spec("SET-007.a")
def test_the_text(app: Any) -> None:
    put(app, "mail.check_minutes", 30)
    written, revision = text(app)
    lines = written.split("\n")
    assert lines[0].startswith("# ")
    mail = lines.index("# Mail")
    assert lines[mail + 1] == "mail.check_minutes = 30"
    assert "look.motion = on" in lines and "computer.lan = off" in lines
    keys = [row.split(" = ")[0].rstrip(" =") for row in lines if row and not row.startswith("#")]
    assert keys == list(settings(app))
    assert revision == 1


@pytest.mark.spec("SET-007.b")
def test_the_text_round_trips(site: Site, app: Any) -> None:
    put(app, "look.motion", False)
    before = len(events(site))
    written, revision = text(app)
    assert check(app, written).changes == 0
    answer = save(app, written, revision)
    assert answer.json() == {"changes": 0, "revision": revision}
    assert len(events(site)) == before


# ── SET-008 ──────────────────────────────────────────────────────────────────
@pytest.mark.spec("SET-008.a")
def test_a_misspelled_key(app: Any) -> None:
    rows = ["# x"] * 11 + ["mail.check_minute = 20"]
    found = check(app, "\n".join(rows))
    assert [(p.line, p.code, p.suggestion) for p in found.problems] == [
        (12, "unknown_key", "mail.check_minutes")
    ]


@pytest.mark.spec("SET-008.b")
def test_every_wrong_line_at_once(app: Any) -> None:
    rows = [
        "# settings",
        "",
        "hello",
        "",
        "look.motion = off",
        "",
        "",
        "look.motion = on",
        "mail.check_minutes = 2",
    ]
    found = check(app, "\n".join(rows))
    assert [(p.line, p.code) for p in found.problems] == [
        (3, "unreadable"),
        (8, "duplicate"),
        (9, "out_of_range"),
    ]
    assert found.problems[1].other == 5
    assert (found.problems[2].low, found.problems[2].high) == (5, 1440)
    assert found.changes == 0


@pytest.mark.spec("SET-008.c")
def test_left_out_keeps_its_value(app: Any) -> None:
    put(app, "mail.check_minutes", 30)
    _, revision = text(app)
    assert save(app, "look.motion = off\n", revision).status_code == 200
    found = settings(app)
    assert found["look.motion"]["value"] is False
    assert found["mail.check_minutes"]["value"] == 30


@pytest.mark.spec("SET-008.d")
def test_checking_stores_nothing(site: Site, app: Any) -> None:
    written, revision = text(app)
    written = replace_line(written, "look.motion", "look.motion = off")
    written = replace_line(written, "look.text_size", "look.text_size = large")
    written = replace_line(written, "mail.check_minutes", "mail.check_minutes=20")
    assert check(app, written).changes == 3
    assert text(app) == (text(app)[0], revision)
    assert settings(app)["look.motion"]["value"] is True
    assert events(site) == []


# ── SET-009 ──────────────────────────────────────────────────────────────────
@pytest.mark.spec("SET-009.a")
def test_all_or_nothing(site: Site, app: Any) -> None:
    written, revision = text(app)
    written = replace_line(written, "look.motion", "look.motion = off")
    written = replace_line(written, "computer.lan", "computer.lan = on")
    written = replace_line(written, "mail.check_minutes", "mail.check_minutes = often")
    answer = save(app, written, revision)
    assert answer.status_code == 422
    problems = answer.json()["error"]["detail"]["problems"]
    assert [p["code"] for p in problems] == ["not_a_number"]
    found = settings(app)
    assert found["look.motion"]["value"] is True and found["computer.lan"]["value"] is False
    assert site.instance.settings.lan is False
    assert events(site) == []


@pytest.mark.spec("SET-009.c")
def test_someone_changed_it_meanwhile(site: Site, app: Any, built: Path) -> None:
    written, revision = text(app)
    sam = log_in(site, next_client(site, built), "sam")
    put(sam, "mail.check_minutes", 20)
    written = replace_line(written, "look.motion", "look.motion = off")
    answer = save(app, written, revision)
    assert answer.status_code == 409
    assert answer.json()["error"]["code"] == "stale"
    assert settings(app)["look.motion"]["value"] is True


# ── SET-010 ──────────────────────────────────────────────────────────────────
@pytest.mark.spec("SET-010.a")
def test_the_text_holds_no_secret(site: Site, app: Any) -> None:
    key = "sk-" + "test-0123456789abcdef"
    site.instance.llm.add_connection(
        "alex",
        "Cloud",
        "openai_compatible",
        "https://api.example.com/v1",
        "m",
        "cloud_small",
        key,
        "",
        "",
    )
    answers = app.get("/api/settings").text + app.get("/api/settings/text").text
    for secret in (key, PASSWORD):
        parts = {secret[i : i + 6] for i in range(len(secret) - 5)}
        assert not any(part in answers for part in parts), secret


def test_a_failed_file_write_rolls_the_database_back(
    site: Site, app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import autodo.settings as store

    def fail(*_: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(store, "save_settings", fail)
    written, revision = text(app)
    written = replace_line(written, "look.motion", "look.motion = off")
    written = replace_line(written, "computer.lan", "computer.lan = on")
    with pytest.raises(OSError, match="disk full"):
        site.instance.setting_store.save("alex", written, revision)
    monkeypatch.undo()
    found = settings(app)
    assert found["look.motion"]["value"] is True and found["computer.lan"]["value"] is False
    assert events(site) == []
