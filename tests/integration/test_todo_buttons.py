"""The buttons that fit what a todo asks (assistant/briefing BRF-028, tasks/todos TDO-016 and
TDO-017, finance/subscriptions SUB-017; change ``buttons-that-fit-the-todo``). Synthetic only."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.core.identity import expiry_key
from autodo.core.subscriptions import DEVICE_PAID_OFF, FIXED_UNTIL
from autodo.core.todos import words as wd
from autodo.ports.todos import TodoState
from autodo.subscriptions import DATES
from autodo.today import CardGone, PressRefused
from tests.fixtures.subscriptions import Subs, day, monthly, subscribed

NEW = "New subscription: Example Streaming. Keep it?"
RISEN = (("11.99", "2026-09-18"), ("11.99", "2026-10-18"), ("13.99", "2026-11-18"))


@pytest.fixture
def subs(tmp_path: Path) -> Iterator[Subs]:
    with subscribed(tmp_path) as found:
        yield found


def new_one(subs: Subs, *paid: tuple[str, str]) -> str:
    """A new subscription's todo; its card's id."""
    subs.added("2026-09-01", since="2026-08-01")
    subs.statement("Example Streaming", *paid)
    (todo,) = [t for t in subs.instance.todos.todos() if not t.closed]
    return f"todo:{todo.item_id}"


def labels(subs: Subs, card: str) -> list[str | None]:
    return [a.label for a in subs.instance.today.card(card).answers]


@pytest.mark.spec("BRF-028.a")
@pytest.mark.spec("BRF-028.b")
def test_keep_it_and_undo(subs: Subs) -> None:
    today = subs.instance.today
    card = new_one(subs, *monthly("2026-09-18", "2026-10-18", "2026-11-18"))
    sub = subs.named("Example Streaming")
    found = today.card(card)
    assert (found.kind, found.title, found.done_words) == ("question", NEW, None)
    assert (found.open_words, found.goes_to) == (
        "Look at the payments",
        ("money", f"plan-{sub.item_id}"),
    )
    assert labels(subs, card) == ["Keep it", "I'll cancel it"]
    assert not today.writes_how(found)

    today.answer("alex", card, "keep")
    assert subs.instance.todos.todo(int(card[5:])).state is TodoState.DONE
    with pytest.raises(CardGone):
        today.card(card)
    today.undo("alex", card)
    assert labels(subs, card) == ["Keep it", "I'll cancel it"]


@pytest.mark.spec("BRF-030.c")
def test_a_choice_has_no_not_needed(subs: Subs) -> None:
    today = subs.instance.today
    card = new_one(subs, *monthly("2026-09-18", "2026-10-18", "2026-11-18"))
    asked = subs.instance.chat.raise_question(
        subs.household, "Which car is this?", answers=("A", "B")
    )
    for each in (card, f"question:{asked}"):
        assert not today.card(each).can_skip
        with pytest.raises(PressRefused):
            today.not_needed("alex", each)
    today.answer("alex", card, "turn")
    assert today.card(card).can_skip


@pytest.mark.spec("BRF-028.c")
def test_i_will_cancel_it_and_undo(subs: Subs) -> None:
    today = subs.instance.today
    card = new_one(subs, *monthly("2026-09-18", "2026-10-18", "2026-11-18"))
    today.answer("alex", card, "turn")
    found = today.card(card)
    assert (found.kind, found.title, found.open_words, found.done_words, found.answers) == (
        "do",
        "Cancel Example Streaming",
        "How to cancel",
        "I've cancelled it",
        (),
    )
    assert today.writes_how(found)
    today.undo("alex", card)
    assert today.card(card).title == NEW
    assert labels(subs, card) == ["Keep it", "I'll cancel it"]


@pytest.mark.spec("TDO-016.a")
def test_a_last_day_to_cancel(subs: Subs) -> None:
    subs.statement("Example Insurance", ("589.00", "2025-02-10"), ("612.00", "2026-02-10"))
    sub = subs.named("Example Insurance")
    subs.instance.subscriptions.answer("alex", DATES, sub.item_id, cancel_by="2027-01-10")
    subs.instance.run_job("deadlines")
    (todo,) = subs.todos("Last day to cancel: Example Insurance")
    follows = subs.instance.todos.followed_items(todo.item_id)
    card = f"todo:{todo.item_id}"
    assert subs.instance.today.card(card).open_words == "Look at the subscription"

    subs.instance.today.answer("alex", card, "turn")
    subs.instance.run_job("deadlines")
    (turned,) = [t for t in subs.instance.todos.todos() if not t.closed]
    assert (turned.item_id, turned.title, turned.due) == (
        todo.item_id,
        "Cancel Example Insurance",
        day("2027-01-10"),
    )
    assert subs.instance.todos.followed_items(todo.item_id) == follows


def test_a_contract_that_ends_links_to_the_paper(subs: Subs) -> None:
    paper = subs.contract("Example Builder", "Example Builder, kitchen", "2027-01-20")
    subs.instance.run_job("deadlines")
    (todo,) = subs.todos("Decide on renewal: Example Builder, kitchen")
    card = subs.instance.today.card(f"todo:{todo.item_id}")
    assert (card.open_words, card.goes_to) == ("Look at the contract", ("papers", str(paper)))
    subs.instance.today.answer("alex", card.id, "turn")
    assert subs.instance.today.card(card.id).title == "Cancel Example Builder, kitchen"


@pytest.mark.spec("TDO-016.b")
def test_in_dutch(subs: Subs) -> None:
    card = new_one(subs, *monthly("2026-09-18", "2026-10-18", "2026-11-18"))
    subs.instance.set_language("alex", "nl")
    assert labels(subs, card) == ["Houden", "Ik zeg het op"]
    subs.instance.today.answer("alex", card, "turn")
    assert subs.instance.today.card(card).title == "Example Streaming opzeggen"


@pytest.mark.spec("TDO-017.a")
@pytest.mark.spec("TDO-017.b")
def test_words_by_kind() -> None:
    passport = wd.one_thing(wd.FROM_DEADLINE, expiry_key("passport"))
    assert passport is not None
    assert wd.words(passport, "en") == wd.Words("How to renew it", "I've renewed it")
    compare = wd.one_thing(wd.FROM_DEADLINE, FIXED_UNTIL)
    assert compare is not None
    assert wd.words(compare, "en") == wd.Words("How to compare", "I've compared them")
    assert wd.one_thing(wd.FROM_BANK, None) == wd.RENEW_BANK
    assert wd.choice(wd.FROM_DEADLINE, DEVICE_PAID_OFF) == wd.SWITCH
    assert wd.choice("user", None) is None
    assert wd.one_thing("user", FIXED_UNTIL) is None


@pytest.mark.spec("TDO-017.b")
def test_a_deadline_card_has_its_words(subs: Subs) -> None:
    terms = {
        "kind": "energy",
        "notice": "30 days",
        "after": "monthly",
        "monthly": 14210,
        "currency": "EUR",
        "for": ["Home"],
    }
    subs.contract("Example Energy", "Example Energy, contract", "2027-02-01", terms)
    subs.instance.run_job("deadlines")
    (todo,) = subs.todos("Compare offers: Example Energy, energy")
    card = subs.instance.today.card(f"todo:{todo.item_id}")
    assert (card.kind, card.open_words, card.done_words) == (
        "do",
        "How to compare",
        "I've compared them",
    )


def rise(subs: Subs) -> str:
    (question,) = [q for q in subs.instance.chat.questions() if "went up" in q.text]
    return f"question:{question.id}"


@pytest.mark.spec("SUB-017.a")
def test_cancel_after_a_rise(subs: Subs) -> None:
    subs.statement("Example Streaming", *RISEN)
    card = rise(subs)
    subs.instance.today.answer("alex", card, "I'll cancel it")
    (todo,) = subs.todos("Cancel Example Streaming")
    sub = subs.named("Example Streaming")
    assert subs.instance.todos.followed_items(todo.item_id) == [sub.item_id]
    assert subs.instance.today.card(f"todo:{todo.item_id}").done_words == "I've cancelled it"

    subs.instance.today.undo("alex", card)
    assert subs.todos("Cancel Example Streaming") == []
    assert rise(subs) == card


@pytest.mark.spec("SUB-017.b")
def test_one_todo_not_two(subs: Subs) -> None:
    new_one(subs, *RISEN)
    card = rise(subs)
    subs.instance.today.answer("alex", card, "I'll cancel it")
    assert [t.title for t in subs.instance.todos.todos() if not t.closed] == [
        "Cancel Example Streaming"
    ]
    subs.instance.today.undo("alex", card)
    assert [t.title for t in subs.instance.todos.todos() if not t.closed] == [NEW]
