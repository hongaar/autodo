"""Events: the service, the tools with Undo, Maybe, and the time zone (tasks/events).

EVT-001.a/b/c, EVT-002.a/b, EVT-004.b/c, EVT-010.a.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.ports.events import EventState
from autodo.ports.scopes import Outcome
from autodo.scopes import ActionRefused
from autodo.settings.region import TIME_ZONE_SETTING
from tests.fixtures.followups import episodes
from tests.fixtures.triage import Triaged, triaged

AMSTERDAM = "Europe/Amsterdam"


@pytest.fixture
def t(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as made:
        made.instance.setting_store.set("alex", TIME_ZONE_SETTING, AMSTERDAM)
        yield made


def _evening(t: Triaged) -> int:
    return t.instance.events.add(
        "alex", t.household, "Parents' evening", "2026-12-09", "16:00", "16:30", "De Regenboog"
    )


def _maybe(t: Triaged) -> int:
    """A Maybe that a workload found in a mail (EVT-004)."""
    t.add(tidy=False)
    t.deliver("Delivery")
    t.sweep()
    mail_id = t.mail("Delivery").item_id
    done = t.instance.assistant.request(
        "event.create",
        t.household,
        {
            "title": "Washing machine delivery",
            "day": "2026-12-09",
            "start": "13:00",
            "end": "17:00",
            "state": "proposed",
            "follows_up": mail_id,
            "source": "mail.extract_actions",
        },
        "the shop gave a delivery window",
    )
    assert done.result is not None
    return int(done.result["event_id"])


# ── an event (EVT-001) ──────────────────────────────────────────────────────
@pytest.mark.spec("EVT-001.a")
def test_a_timed_event(t: Triaged) -> None:
    found = t.instance.events.event(_evening(t))
    assert (found.state, found.scope_id, found.place) == (
        EventState.PLANNED,
        t.household,
        "De Regenboog",
    )
    assert found.when.starts_at is not None and found.when.ends_at is not None
    assert found.when.starts_at.isoformat() == "2026-12-09T16:00:00+01:00"
    assert found.when.ends_at.isoformat() == "2026-12-09T16:30:00+01:00"


@pytest.mark.spec("EVT-001.b")
def test_an_all_day_event(t: Triaged) -> None:
    item_id = t.instance.events.add("alex", t.household, "Museum trip", "2026-12-17")
    found = t.instance.events.event(item_id)
    assert found.when.all_day and found.when.day.isoformat() == "2026-12-17"


@pytest.mark.spec("EVT-001.c")
def test_wrong_times_are_refused(t: Triaged) -> None:
    events = t.instance.events
    with pytest.raises(ActionRefused, match="ends after it starts"):
        events.add("alex", t.household, "Call", "2026-12-09", "16:00", "15:00")
    with pytest.raises(ActionRefused, match="title"):
        events.add("alex", t.household, "  ", "2026-12-09")
    assert events.events() == []


# ── tools with Undo (EVT-002) ───────────────────────────────────────────────
@pytest.mark.spec("EVT-002.a")
def test_a_change_and_its_undo(t: Triaged) -> None:
    events, assistant = t.instance.events, t.instance.assistant
    tool = assistant.tool("event.change")
    assert (str(tool.effect), str(tool.default_level)) == ("internal", "act_with_undo")
    item_id = events.add(
        "alex", t.household, "Call with Studio Vos", "2026-12-10", "10:00", "11:00"
    )
    done = assistant.request(
        "event.change",
        t.household,
        {"event_id": item_id, "start": "14:00", "end": "15:00"},
        "Studio Vos asked to move the call",
    )
    assert done.action_id is not None
    moved = events.event(item_id).when
    assert moved.starts_at is not None and moved.starts_at.hour == 14
    action = assistant.action(done.action_id)
    assert action.reason == "Studio Vos asked to move the call"
    assistant.undo("alex", done.action_id)
    back = events.event(item_id).when
    assert back.starts_at is not None and back.ends_at is not None
    assert (back.starts_at.hour, back.ends_at.hour) == (10, 11)


@pytest.mark.spec("EVT-002.b")
def test_remove_with_undo(t: Triaged) -> None:
    events = t.instance.events
    item_id = _maybe(t)
    events.keep("alex", item_id)
    sources = events.sources(item_id)
    action = events.remove("alex", item_id)
    assert action is not None and events.events() == []
    t.instance.assistant.undo("alex", action)
    assert [e.title for e in events.events()] == ["Washing machine delivery"]
    assert events.sources(item_id) == sources != []


# ── Maybe (EVT-004) ─────────────────────────────────────────────────────────
@pytest.mark.spec("EVT-004.b")
def test_keep(t: Triaged) -> None:
    item_id = _maybe(t)
    assert t.instance.events.event(item_id).state is EventState.PROPOSED
    t.instance.events.keep("alex", item_id)
    assert t.instance.events.event(item_id).state is EventState.PLANNED


@pytest.mark.spec("EVT-004.c")
def test_not_right(t: Triaged) -> None:
    item_id = _maybe(t)
    t.instance.events.not_right("alex", item_id)
    assert t.instance.events.event(item_id).state is EventState.DISMISSED
    (episode,) = [e for e in episodes(t.instance, t.household) if e.item_id == item_id]
    assert episode.outcome is Outcome.REJECTED


# ── the time zone (EVT-010) ─────────────────────────────────────────────────
@pytest.mark.spec("EVT-010.a")
def test_a_later_zone_change_moves_nothing(t: Triaged) -> None:
    item_id = _evening(t)
    t.instance.setting_store.set("alex", TIME_ZONE_SETTING, "Europe/London")
    when = t.instance.events.event(item_id).when
    assert when.starts_at is not None
    assert when.starts_at.isoformat() == "2026-12-09T16:00:00+01:00"
