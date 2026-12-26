"""The logbook: what changed in autodo itself and what people did (change ``two-activity-lists``).

USR-015.a, USR-016 to USR-018, CFG-049.b. Synthetic only.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest

from autodo.core import logbook as rules
from autodo.core.generations import PUBLISHED
from autodo.core.logbook import Entry, Kind
from autodo.logbook import ENOUGH, Logbook
from autodo.ports.jobs import JobStatus
from autodo.ports.store import CHANGE_CODES
from autodo.settings.region import TIME_ZONE_SETTING
from tests.fixtures.assistant import item, scope, svc
from tests.fixtures.llm import Rig

NOON = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)


@pytest.fixture
def book(rig: Rig) -> Logbook:
    """The logbook of a rig whose set-up is long ago, at noon in UTC."""
    rig.claimed.clock.now = NOON
    zone(rig, "UTC")
    return Logbook(rig.instance)


def zone(rig: Rig, name: str) -> None:
    with rig.instance.store.session() as session:
        session.set_setting(TIME_ZONE_SETTING, name, rig.instance.attribution("system"))


def sync(
    rig: Rig, at: datetime, status: JobStatus = JobStatus.SUCCEEDED, message: str = ""
) -> None:
    with rig.instance.store.session() as session:
        run = session.start_job_run("sync", "job:sync", rig.instance.instance_id, None, at)
        session.finish_job_run(run, status, message or f"{PUBLISHED} 1", at)


def event(rig: Rig, at: datetime, code: str = "mail.put_away", title: str = "A mail") -> None:
    rig.claimed.clock.now = at
    rig.instance.record("user:alex", "test", code, {"title": title})


def lines(book: Logbook, kind: Kind | None = None) -> dict[date, list[Entry]]:
    return dict(book.view(kind)[0])


@pytest.mark.spec("USR-016.a", "ACT-009.d")
def test_backups_of_a_day(rig: Rig, book: Logbook) -> None:
    yesterday = NOON - timedelta(days=1)
    for hour in range(13, 22):
        sync(rig, yesterday.replace(hour=hour))
    sync(rig, yesterday.replace(hour=14, minute=30), JobStatus.FAILED, "the disk is full")
    sync(rig, yesterday.replace(hour=22), message="everything is up to date (generation 9)")
    for hour in range(8, 12):
        sync(rig, NOON.replace(hour=hour))
    found = lines(book, "backups")
    assert [(e.code, e.count, e.at.hour) for e in found[NOON.date()]] == [("backup.made", 4, 11)]
    assert [(e.code, e.count, e.at.hour) for e in found[yesterday.date()]] == [
        ("backup.made", 9, 21),
        ("backup.failed", 1, 14),
    ]


@pytest.mark.spec("USR-016.a")
def test_a_day_is_one_of_the_users_time_zone(rig: Rig, book: Logbook) -> None:
    sync(rig, datetime(2026, 12, 9, 22, 30, tzinfo=UTC))
    sync(rig, datetime(2026, 12, 9, 23, 30, tzinfo=UTC))
    assert [len(found) for found in lines(book, "backups").values()] == [1]
    zone(rig, "Europe/Amsterdam")
    found = lines(book, "backups")
    assert {day: (e.count, e.at.hour) for day, [e] in found.items()} == {
        date(2026, 12, 10): (1, 0),
        date(2026, 12, 9): (1, 23),
    }
    assert [day for day, _ in book.view("backups", date(2026, 12, 10))[0]] == [date(2026, 12, 9)]


@pytest.mark.spec("USR-016.b")
def test_calendar_fetches_of_a_day(rig: Rig, book: Logbook) -> None:
    feed = rig.instance.calendar
    token = feed.new_url("alex").rpartition("/")[2].removesuffix(".ics")
    for client in ["Google Calendar"] * 11 + ["Thunderbird"]:
        rig.claimed.clock.advance(minutes=1)
        assert feed.fetch(token, client, "https://autodo.example.com") is not None
    found = [e for e in lines(book, "connections")[NOON.date()] if e.code == "calendar.fetched"]
    assert [(e.facts["client"], e.count) for e in found] == [
        ("Thunderbird", 1),
        ("Google Calendar", 11),
    ]


@pytest.mark.spec("USR-017.a")
def test_a_busy_day_hides_nothing(rig: Rig, book: Logbook) -> None:
    event(rig, NOON - timedelta(days=2), "login")
    for n in range(ENOUGH + 20):
        event(rig, NOON - timedelta(minutes=n))
    assert "login" not in {e.code for found in lines(book).values() for e in found}
    found = lines(book, "logins")
    assert [e.code for e in found[NOON.date() - timedelta(days=2)]] == ["login"]


@pytest.mark.spec("USR-017.b", "CFG-049.b")
def test_no_day_is_cut_in_two(rig: Rig, book: Logbook) -> None:
    before = {e.id for found in lines(book).values() for e in found}
    for n in range(3 * 70):
        event(rig, NOON - timedelta(days=n % 3, minutes=n), title=f"Mail {n}")
    seen: list[tuple[date, list[Entry]]] = []
    answers = 0
    older: date | None = None
    while True:
        days, more = book.view(before=older)
        answers += 1
        seen += days
        if not more:
            break
        older = days[-1][0]
    assert answers == 2
    assert len({day for day, _ in seen}) == len(seen)
    shown = [e.id for _, found in seen for e in found if e.id not in before]
    assert len(shown) == len(set(shown)) == 210


@pytest.mark.spec("USR-018.a")
def test_autodos_own_work_is_not_repeated(rig: Rig, book: Logbook) -> None:
    household = scope(rig)
    for n in range(14):
        mail = item(rig, household.id, f"Newsletter {n}")
        done = svc(rig).request(
            "example.file", household.id, {"item_id": mail, "folder": "Noise"}, "News."
        )
        assert done.state == "applied"
    letter = item(rig, household.id)
    asked = svc(rig).request(
        "example.rename", household.id, {"item_id": letter, "tag": "bill"}, "A bill."
    )
    svc(rig).reject("alex", asked.action_id or 0)
    found = [e for e in lines(book)[NOON.date()] if e.kind == "items"]
    assert [(e.code, e.actor) for e in found] == [("action.rejected", "user:alex")]
    with rig.instance.store.session() as session:
        codes = [e.code for e in session.list_events(0, 1000)]
    assert (codes.count("action.applied"), codes.count("action.proposed")) == (14, 1)


@pytest.mark.spec("USR-018.b")
def test_every_code_has_its_place() -> None:
    kinds = {code: rules.kind_of(code) for code in CHANGE_CODES}
    assert {code for code, kind in kinds.items() if kind is None} == rules.LEFT_OUT
    families = {code.partition(".")[0] for code in CHANGE_CODES}
    assert set(rules.FAMILIES) == families, "a family without codes, or codes without a family"
    assert set(rules.CODES) <= CHANGE_CODES
