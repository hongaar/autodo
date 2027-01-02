"""Today's service: what becomes a card, presses with Undo, putting off, the outlook and Put away
(assistant/briefing, tasks/todos; change ``redesign-today``). Synthetic world only.

BRF-007.b, BRF-008.a/b/c, BRF-009.a, BRF-011.a/b/c/d, BRF-013.a/b, BRF-014.a/b/c, TDO-010.a/b/c,
TDO-011.a/b. The headline's rules are in tests/unit/test_today_rules.py, the problem cards in
tests/integration/test_mail_sweep.py.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pytest

from autodo.core.assistant.tools import InvalidInput
from autodo.ports.assistant import ASSISTANT, NewAction, State
from autodo.ports.scopes import Outcome
from autodo.ports.todos import TodoState
from autodo.receipt import Receipt
from autodo.today import Everywhere
from autodo.todos import ActionRefused
from tests.fixtures.assistant import item
from tests.fixtures.llm import Rig, make_rig
from tests.fixtures.synthetic.assistant import EXAMPLE, REMOVED
from tests.fixtures.triage import Triaged, triaged
from tests.fixtures.vat import vat_instance

WED = datetime(2026, 12, 9, 15, 0, tzinfo=UTC)


@dataclass
class Areas:
    """One area in view, as the API's area filter gives it (API-005)."""

    chosen: int | None

    def keeps(self, scope_id: int | None) -> bool:
        return self.chosen is None or scope_id == self.chosen

    def area_of(self, scope_id: int | None) -> int | None:
        return scope_id


@pytest.fixture
def rig(tmp_path: Path) -> Iterator[Rig]:
    made = make_rig(tmp_path / "state", modules=(EXAMPLE,))
    made.claimed.clock.now = WED
    yield made
    REMOVED.clear()
    made.instance.close()


def area(rig: Rig, name: str = "Household") -> int:
    found = {s.name: s.id for s in rig.instance.scopes.scopes()}
    if name in found:
        return found[name]
    return rig.instance.scopes.add_scope("alex", name).id


def todo(rig: Rig, title: str, due: str = "", lead: int | None = None, where: str = "") -> int:
    return rig.instance.todos.add("alex", area(rig, where or "Household"), title, due, lead=lead)


def made_todo(rig: Rig, title: str, **details: Any) -> int:
    """A todo the assistant made, with card details (TDO-011)."""
    inputs: dict[str, Any] = {"title": title, "source": "mail.extract_actions"}
    if details:
        inputs["details"] = details
    done = rig.instance.assistant.request("todo.create", area(rig), inputs, "the mail asks")
    assert done.result is not None, done
    return int(done.result["todo_id"])


def ids(rig: Rig, chosen: int | None = None) -> list[str]:
    return [c.id for c in rig.instance.today.cards(Areas(chosen))]


# ── TDO-010 putting a todo off ──────────────────────────────────────────────
@pytest.mark.spec("TDO-010.a", "BRF-011.c")
def test_put_off_until_tomorrow(rig: Rig) -> None:
    daycare = todo(rig, "Sign the daycare renewal", "2026-12-11")
    card = f"todo:{daycare}"
    assert card in ids(rig)
    back = rig.instance.today.later("alex", card, "tomorrow")
    assert back == datetime(2026, 12, 10, 8, 0, tzinfo=UTC)
    assert card not in ids(rig)
    rig.claimed.clock.now = datetime(2026, 12, 10, 7, 59, tzinfo=UTC)
    assert card not in ids(rig)
    rig.claimed.clock.now = datetime(2026, 12, 10, 8, 0, tzinfo=UTC)
    assert card in ids(rig)
    assert rig.instance.todos.todo(daycare).due == date(2026, 12, 11)
    with rig.instance.store.session() as session:
        events = session.list_events(0, 50)
    assert any(e.actor == "user:alex" and e.code.endswith(".later") for e in events)


@pytest.mark.spec("TDO-010.b")
def test_next_week_and_undone(rig: Rig) -> None:
    found = todo(rig, "Return the library books")
    card = f"todo:{found}"
    rig.instance.today.later("alex", card, "next_week")
    assert rig.instance.todos.put_off_until(found) == datetime(2026, 12, 16, 8, 0, tzinfo=UTC)
    assert card not in ids(rig)
    rig.instance.today.undo("alex", card)
    assert card in ids(rig)
    assert rig.instance.todos.put_off_until(found) is None


@pytest.mark.spec("TDO-010.c")
def test_only_open_todos_are_put_off(rig: Rig) -> None:
    found = todo(rig, "Call the bank")
    rig.instance.todos.set_state("alex", found, TodoState.DONE)
    with pytest.raises(ActionRefused):
        rig.instance.todos.put_off("alex", found, "tomorrow")
    assert rig.instance.todos.put_off_until(found) is None


@pytest.mark.spec("TDO-010.d")
def test_put_off_for_three_days(rig: Rig) -> None:
    found = todo(rig, "Pick up the bike")
    card = f"todo:{found}"
    back = rig.instance.today.later("alex", card, "three_days")
    assert back == datetime(2026, 12, 12, 8, 0, tzinfo=UTC)
    rig.claimed.clock.now = datetime(2026, 12, 12, 7, 59, tzinfo=UTC)
    assert card not in ids(rig)
    rig.claimed.clock.now = datetime(2026, 12, 12, 8, 0, tzinfo=UTC)
    assert card in ids(rig)


# ── TDO-011 card details on a todo ──────────────────────────────────────────
@pytest.mark.spec("TDO-011.a")
def test_details_are_kept(rig: Rig) -> None:
    steps = ["Open the parent portal.", "Go to Contracts.", "Sign with the code they text you."]
    found = made_todo(
        rig,
        "Sign the daycare renewal",
        why="Due Friday. Sign it in the parent portal.",
        steps=steps,
        link="https://portal.example.com",
        link_label="Open the portal",
        done_words="I've signed it",
    )
    details = rig.instance.todos.todo(found).details
    assert details.why == "Due Friday. Sign it in the parent portal."
    assert details.steps == tuple(steps)
    assert (details.link, details.link_label) == ("https://portal.example.com", "Open the portal")
    card = rig.instance.today.card(f"todo:{found}")
    assert (card.why, card.done_words) == (details.why, "I've signed it")
    opened = rig.instance.today.opened(card)
    assert [s.text for s in opened.steps] == steps and opened.link == "https://portal.example.com"


@pytest.mark.spec("TDO-011.b")
def test_a_link_that_is_not_a_web_address_is_refused(rig: Rig) -> None:
    before = rig.instance.todos.todos()
    with pytest.raises(InvalidInput, match="link"):
        rig.instance.assistant.request(
            "todo.create",
            area(rig),
            {"title": "Click this", "details": {"link": "javascript:alert(1)"}},
            "the mail asks",
        )
    assert rig.instance.todos.todos() == before


# ── BRF-008 what becomes a card ─────────────────────────────────────────────
@pytest.fixture
def mailed(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as made:
        made.rig.claimed.clock.now = WED
        yield made


@pytest.mark.spec("BRF-008.a")
def test_what_waits_becomes_cards(mailed: Mailed) -> None:
    instance = mailed.instance
    home = mailed.household
    todo_id = instance.todos.add("alex", home, "Sign the daycare renewal", "2026-12-11")
    instance.chat.raise_question(home, "Home or business?", answers=("Home", "Business"))
    instance.assistant.request(
        "todo.create", home, {"title": "Book the car inspection"}, "a letter", propose=True
    )
    letter = instance.scopes.add_item("user:alex", home, "document", "Renewal-2027.pdf", "user")
    instance.subjects.link(
        ASSISTANT, todo_id, letter, "follows_up", "same contract", confidence=0.5, threshold=0.9
    )
    first = instance.subjects.create(
        ASSISTANT, home, "De Kleine Beer", "organisation", reason="a mail"
    )
    second = instance.subjects.create(
        ASSISTANT, home, "de kleine beer", "organisation", reason="a mail"
    )
    assert first and second
    mailed.add(tidy=False)
    mailed.decisions["Something odd"] = ("noise", 0.3, "not sure")
    mailed.deliver("Something odd")
    mailed.sweep()
    cards = instance.today.cards(Areas(home))
    kinds = sorted(c.id.split(":")[0] for c in cards if not c.problem)
    assert kinds == ["action", "link", "mail", "question", "subject", "todo"], kinds
    for card in cards:
        if not card.problem:
            assert card.kind in ("do", "question") and card.area == home and card.title


@pytest.mark.spec("BRF-008.b")
def test_what_has_not_come_up_is_not_a_card(rig: Rig) -> None:
    todo(rig, "Book the car inspection", "2027-02-14", lead=30)
    done = todo(rig, "Call the bank")
    rig.instance.todos.set_state("alex", done, TodoState.DONE)
    assert ids(rig) == []


@pytest.mark.spec("BRF-008.c")
def test_one_area_in_view(rig: Rig) -> None:
    home = todo(rig, "Water the plants")
    work = todo(rig, "Send the invoice", where="Business")
    assert ids(rig, area(rig)) == [f"todo:{home}"]
    assert set(ids(rig)) == {f"todo:{home}", f"todo:{work}"}


# ── BRF-009 order ───────────────────────────────────────────────────────────
@pytest.mark.spec("BRF-009.a")
def test_the_order(rig: Rig) -> None:
    later = todo(rig, "Sign the daycare renewal", "2026-12-11")
    late = todo(rig, "Pay the dentist bill", "2026-12-08")
    question = rig.instance.chat.raise_question(area(rig), "Home or business?")
    down = rig.add("local-down", "local")
    rig.llm.check_service("alex", down.id)
    assert ids(rig) == [
        f"problem:model:{down.id}",
        f"todo:{late}",
        f"todo:{later}",
        f"question:{question}",
    ]


@pytest.mark.spec("BRF-007.b")
def test_mostly_clear_from_the_service(rig: Rig) -> None:
    todo(rig, "Sign the daycare renewal", "2026-12-11", lead=7)
    rig.instance.chat.raise_question(area(rig), "Home or business?", answers=("Home", "Business"))
    report = rig.instance.today.report(Everywhere())
    assert (report.weather, len(report.cards)) == ("mostly_clear", 2)


# ── BRF-011 presses with Undo ───────────────────────────────────────────────
@pytest.mark.spec("BRF-011.a")
def test_done_and_undone(rig: Rig) -> None:
    found = made_todo(rig, "Pay the dentist bill", done_words="I've paid it")
    card = f"todo:{found}"
    assert rig.instance.today.card(card).stamp == "paid"
    assert rig.instance.today.done("alex", card)
    assert rig.instance.todos.todo(found).state is TodoState.DONE
    assert card not in ids(rig)
    rig.instance.today.undo("alex", card)
    assert rig.instance.todos.todo(found).state is TodoState.OPEN
    assert card in ids(rig)


@pytest.mark.spec("BRF-011.b")
def test_an_answer_is_remembered(rig: Rig) -> None:
    home = area(rig)
    roof = rig.instance.scopes.add_item("user:alex", home, "document", "Bakker Dakwerken", "user")
    text = "€240 to Bakker Dakwerken. Home or business?"
    asked = rig.instance.chat.raise_question(home, text, roof, answers=("Home", "Business"))
    rig.instance.today.answer("alex", f"question:{asked}", "Business")
    question = rig.instance.chat.question(asked)
    assert (question.state, question.answer) == ("answered", "Business")
    with rig.instance.store.session() as session:
        episodes = session.episodes([home], 0, 50)
    assert any(e.outcome is Outcome.ANSWERED for e in episodes)
    again = rig.instance.chat.raise_question(home, text, roof, answers=("Home", "Business"))
    assert again == asked
    assert f"question:{asked}" not in ids(rig)


@pytest.mark.spec("BRF-011.d")
def test_this_is_not_for_me(rig: Rig) -> None:
    found = made_todo(rig, "Return the trip form")
    card = f"todo:{found}"
    rig.instance.today.not_for_me("alex", card)
    dropped = rig.instance.todos.todo(found)
    assert (dropped.state, dropped.dismiss_reason) == (TodoState.DISMISSED, "not_wanted")
    with rig.instance.store.session() as session:
        episodes = session.episodes([area(rig)], 0, 50)
    assert any(e.outcome is Outcome.REJECTED for e in episodes)
    rig.instance.today.undo("alex", card)
    assert rig.instance.todos.todo(found).state is TodoState.OPEN


def test_a_proposal_is_answered_on_its_card(rig: Rig) -> None:
    home = area(rig)
    done = rig.instance.assistant.request(
        "todo.create", home, {"title": "Book the car inspection"}, "a letter", propose=True
    )
    card = f"action:{done.action_id}"
    assert [a.id for a in rig.instance.today.card(card).answers] == ["yes", "no"]
    rig.instance.today.answer("alex", card, "no")
    assert rig.instance.assistant.action(done.action_id or 0).state is State.REJECTED
    rig.instance.today.undo("alex", card)
    assert rig.instance.assistant.action(done.action_id or 0).state is State.PROPOSED
    rig.instance.today.answer("alex", card, "yes")
    assert rig.instance.assistant.action(done.action_id or 0).state is State.APPLIED


# ── BRF-013 the outlook ─────────────────────────────────────────────────────
@pytest.mark.spec("BRF-013.a")
def test_what_is_coming(rig: Rig) -> None:
    home = area(rig)
    rig.instance.assistant.set_level("alex", home, "todo.create", "off")
    todo(rig, "Book the car inspection", "2026-12-20", lead=3)
    todo(rig, "File the tax return", "2027-05-01", lead=3)
    rig.instance.subjects.create(
        "user:alex",
        home,
        "Family car",
        "car",
        [{"text": "APK until 2026-12-15", "key": "example.expiry", "value": "2026-12-15"}],
    )
    coming = rig.instance.today.outlook(Everywhere())
    assert [(c.title, c.day) for c in coming] == [
        ("Family car", date(2026, 12, 15)),
        ("Book the car inspection", date(2026, 12, 20)),
    ]


@pytest.mark.spec("BRF-013.b")
def test_the_vat_return_in_the_outlook(tmp_path: Path) -> None:
    with vat_instance(tmp_path) as v:
        v.rec.claimed.clock.now = datetime(2026, 12, 20, 9, 0, tzinfo=UTC)
        coming = v.instance.today.outlook(Areas(v.bv))
        (vat,) = [c for c in coming if c.kind == "vat"]
        assert vat.day == date(2026, 12, 31) and vat.title == "Example BV"
        assert vat.vat_minor == 0


# ── BRF-014 put away ────────────────────────────────────────────────────────
def applied(
    rig: Rig,
    tool: str,
    at: datetime,
    state: State = State.APPLIED,
    mail: int | None = None,
    result: dict[str, Any] | None = None,
) -> None:
    with rig.instance.store.session() as session:
        action_id = session.add_action(
            NewAction(area(rig), tool, "internal", "act", ASSISTANT, {}, "", (), (), state),
            rig.instance.attribution(ASSISTANT),
        )
        if mail is not None:
            session.finish_action(action_id, state, {"item_id": mail}, None, mail)
        if result is not None:
            session.finish_action(action_id, state, result, None, None)
        session.c.execute(_at(action_id, at))


def _at(action_id: int, at: datetime) -> Any:
    from sqlalchemy import update

    from autodo.adapters.sqlite import tables as t

    return update(t.action).where(t.action.c.id == action_id).values(created_at=at.isoformat())


@pytest.mark.spec("BRF-014.a", "BRF-014.c")
def test_counts_per_place(rig: Rig) -> None:
    since = datetime(2026, 12, 8, 0, 0, tzinfo=UTC)
    for n in range(3):
        applied(rig, "mail.move", since.replace(hour=10), mail=item(rig, area(rig), f"Mail {n}"))
    applied(rig, "archive.file", since.replace(hour=11))
    applied(rig, "archive.file", since.replace(hour=12), State.UNDONE)
    applied(rig, "reconciliation.match", since.replace(hour=13), result={"confirmed": 1})
    applied(rig, "mail.move", datetime(2026, 12, 7, 23, 50, tzinfo=UTC))
    put = rig.instance.today.put_away(Everywhere())
    assert (put.mail, put.papers, put.money) == (3, 1, 1)


@pytest.mark.spec("BRF-014.e")
def test_only_matched_payments_count_under_money(rig: Rig) -> None:
    at = datetime(2026, 12, 8, 10, 0, tzinfo=UTC)
    applied(rig, "ledger.import_statement", at, result={"accounts": [{"new": 5}]})
    applied(rig, "reconciliation.match", at, result={"confirmed": 2, "proposed": 1})
    applied(rig, "reconciliation.match", at, result={"confirmed": 0, "proposed": 1})
    assert rig.instance.today.put_away(Everywhere()).money == 2
    _, recent, _ = Receipt(rig.instance).view(lambda _scope: True, place=None, how=None)
    assert recent["money"] == 2


@pytest.mark.spec("BRF-014.d", "ACT-020.c")
def test_a_mail_counts_once(rig: Rig) -> None:
    at = datetime(2026, 12, 8, 10, 0, tzinfo=UTC)
    letter = item(rig, area(rig), "School trip")
    for tool in ("mail.label", "mail.mark_read", "mail.move", "todo.create"):
        applied(rig, tool, at, mail=letter)
    assert rig.instance.today.put_away(Everywhere()).mail == 1
    _, recent, _ = Receipt(rig.instance).view(lambda _scope: True, place=None, how=None)
    assert recent["mail"] == 1


@pytest.mark.spec("BRF-014.b")
def test_mail_that_did_not_need_you(mailed: Triaged) -> None:
    mailed.add(tidy=False)
    for n in range(14):
        subject = f"Newsletter {n}"
        mailed.decisions[subject] = ("noise", 0.95, "a newsletter")
        mailed.deliver(subject)
    mailed.sweep()
    assert mailed.instance.today.put_away(Everywhere()).noise == 14


Mailed = Triaged
