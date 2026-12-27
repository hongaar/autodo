"""Subscriptions found in payments, contracts joining, dates as deadlines, one todo when new, one
question per rise, and a user's answers (finance/subscriptions SUB-001 to SUB-007, SUB-010).

Synthetic only: IBANs are made at runtime with the bank code ``FAKE``."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.core.assistant.links import ABOUT
from autodo.core.assistant.tools import Effect
from autodo.core.subscriptions import ACTIVE, CANCEL_BY, DISMISSED, MONTH, QUARTER, STOPPED, YEAR
from autodo.ports.assistant import State
from autodo.ports.todos import TodoState
from autodo.scopes import ActionRefused
from autodo.subscriptions import CONTRACT_OF, DATES, DISMISS, RENAME, STOP, TERMS
from tests.fixtures.subscriptions import Subs, day, monthly, subscribed

STREAMING = ("2026-09-18", "2026-10-18", "2026-11-18")


@pytest.fixture
def subs(tmp_path: Path) -> Iterator[Subs]:
    with subscribed(tmp_path) as found:
        yield found


# ── SUB-001 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("SUB-001.a")
def test_a_subscription_about_a_person(subs: Subs) -> None:
    subs.statement("Vodafone", *monthly(*STREAMING, amount="25.00"))
    sub = subs.named("Vodafone")
    sam = subs.instance.subjects.create("user:alex", subs.household, "Sam", "person")
    assert sam is not None
    subs.instance.subjects.link("user:alex", sub.item_id, sam, ABOUT)

    opened = subs.instance.subscriptions.get(sub.item_id)
    assert (opened.name, opened.cadence, opened.minor, opened.currency) == (
        "Vodafone",
        MONTH,
        2500,
        "EUR",
    )
    assert opened.scope_id == subs.household
    assert [s.name for s in subs.instance.subjects.about(sub.item_id)] == ["Sam"]
    page = subs.instance.subjects.subject_page(sam).page
    assert [row.other.id for row in page.incoming[ABOUT]] == [sub.item_id]


# ── SUB-002 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("SUB-002.a")
def test_three_monthly_payments(subs: Subs) -> None:
    subs.statement("Example Streaming", *monthly(*STREAMING))
    (sub,) = subs.all()
    assert (sub.name, sub.state, sub.cadence, sub.minor, sub.currency) == (
        "Example Streaming",
        ACTIVE,
        MONTH,
        1399,
        "EUR",
    )
    with subs.instance.store.session() as session:
        assert session.list_attempts() == []


@pytest.mark.spec("SUB-002.b")
def test_irregular_or_varying_payments_are_not_one(subs: Subs) -> None:
    subs.statement(
        "Supermarkt Groen",
        ("42.10", "2026-10-01"),
        ("38.75", "2026-10-05"),
        ("51.20", "2026-10-24"),
        ("44.00", "2026-12-06"),
        by_iban=False,
    )
    subs.statement(
        "Example Shop", ("12.00", "2026-09-03"), ("48.50", "2026-10-03"), ("20.00", "2026-11-03")
    )
    assert subs.all() == []


@pytest.mark.spec("SUB-002.c")
def test_yearly_after_two(subs: Subs) -> None:
    subs.statement("Example Insurance", ("589.00", "2025-02-10"), ("612.00", "2026-02-10"))
    (sub,) = subs.all()
    assert (sub.state, sub.cadence, sub.minor) == (ACTIVE, YEAR, 61200)


@pytest.mark.spec("SUB-002.d")
def test_found_again_changes_nothing(subs: Subs) -> None:
    subs.statement("Example Streaming", *monthly(*STREAMING))
    subs.statement("Example Gym", *monthly(*STREAMING, amount="30.00"))
    gym = subs.named("Example Gym")
    subs.instance.subscriptions.answer("alex", DISMISS, gym.item_id)
    todos = len(subs.instance.todos.todos())

    subs.statement("Example Streaming", *monthly(*STREAMING))
    subs.statement(
        "Example Gym", *monthly("2026-12-01", "2027-01-01", "2027-02-01", amount="30.00")
    )
    subs.instance.subscriptions.check()

    assert [s.name for s in subs.all() if s.name == "Example Streaming"] == ["Example Streaming"]
    assert len(subs.instance.todos.todos()) == todos
    assert subs.named("Example Gym").state == DISMISSED


# ── SUB-003 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("SUB-003.a")
def test_a_policy_joins_its_payments(subs: Subs) -> None:
    subs.statement("Example Insurance", ("589.00", "2025-02-10"), ("612.00", "2026-02-10"))
    paper = subs.contract("Example Insurance", "Example Insurance, car policy 2026", "2027-02-10")
    subs.contract("Example Builder", "Example Builder, kitchen", "2027-05-01")

    sub = subs.named("Example Insurance")
    assert (sub.renews_on, sub.renews_from) == (day("2027-02-10"), "paper")
    assert subs.instance.subscriptions.contracts(sub) == [paper]
    with subs.instance.store.session() as session:
        assert session.find_link(paper, sub.item_id, CONTRACT_OF) is not None
    assert [s.name for s in subs.all()] == ["Example Insurance"]


# ── SUB-004 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("SUB-004.a")
def test_a_yearly_plan_gets_its_todo(subs: Subs) -> None:
    subs.statement("Example Insurance", ("589.00", "2025-02-10"), ("612.00", "2026-02-10"))
    sub = subs.named("Example Insurance")
    subs.instance.subscriptions.answer("alex", DATES, sub.item_id, cancel_by="2027-01-10")

    subs.instance.run_job("deadlines")
    subs.instance.run_job("deadlines")

    (todo,) = subs.todos("Last day to cancel: Example Insurance")
    assert todo.due == day("2027-01-10")


@pytest.mark.spec("SUB-004.b")
def test_a_monthly_plan_gets_none(subs: Subs) -> None:
    subs.statement("Vodafone", *monthly(*STREAMING, amount="25.00"))
    sub = subs.named("Vodafone")
    subs.instance.subscriptions.answer(
        "alex", DATES, sub.item_id, renews_on="2027-01-10", cancel_by="2026-12-20"
    )

    subs.instance.run_job("deadlines")

    assert subs.facts(subs.named("Vodafone")) == []
    assert subs.instance.todos.following(sub.item_id) == []


@pytest.mark.spec("SUB-004.c")
def test_without_cancel_by_the_renewal(subs: Subs) -> None:
    subs.today("2027-02-28")
    subs.statement(
        "Example Hosting",
        ("29.04", "2026-06-08"),
        ("29.04", "2026-09-08"),
        ("29.04", "2026-12-08"),
    )
    sub = subs.named("Example Hosting")
    assert sub.cadence == QUARTER
    subs.instance.subscriptions.answer("alex", DATES, sub.item_id, renews_on="2027-03-08")

    subs.instance.run_job("deadlines")

    (todo,) = subs.todos("Decide on renewal: Example Hosting")
    assert todo.due == day("2027-03-08")


# ── SUB-005 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("SUB-005.a")
def test_first_found_one_todo(subs: Subs) -> None:
    subs.added("2026-09-01", since="2026-08-01")
    subs.statement("Example Streaming", *monthly(*STREAMING))
    subs.statement("Example Streaming", *monthly(*STREAMING))
    sub = subs.named("Example Streaming")
    (todo,) = subs.todos("New subscription: Example Streaming. Keep it?")
    assert todo.due is None
    assert [t.item_id for t in subs.instance.todos.following(sub.item_id)] == [todo.item_id]

    subs.instance.todos.set_state("alex", todo.item_id, TodoState.DISMISSED)
    subs.instance.subscriptions.check()
    assert subs.todos("New subscription: Example Streaming. Keep it?") == []
    assert subs.named("Example Streaming").todo_asked


@pytest.mark.spec("SUB-005.b")
def test_found_in_a_new_accounts_history_no_todo(subs: Subs) -> None:
    subs.statement("Example Streaming", *monthly(*STREAMING))
    subs.today("2026-12-19")
    subs.statement("Example Streaming", ("13.99", "2026-12-18"))
    subs.instance.subscriptions.check()

    assert subs.named("Example Streaming").state == ACTIVE
    assert subs.instance.todos.todos() == []


@pytest.mark.spec("SUB-005.c")
def test_a_history_too_short_to_tell_no_todo(subs: Subs) -> None:
    subs.added("2026-09-05", since="2026-09-01")
    subs.statement("Example Streaming", *monthly(*STREAMING))
    subs.instance.subscriptions.check()

    assert subs.named("Example Streaming").state == ACTIVE
    assert subs.instance.todos.todos() == []


# ── SUB-006 ─────────────────────────────────────────────────────────────────────
RISE = "Example Streaming went up from € 11,99 to € 13,99 a month. Keep it?"


@pytest.mark.spec("SUB-006.a")
def test_up_by_more_than_five_percent(subs: Subs) -> None:
    subs.statement(
        "Example Streaming",
        ("11.99", "2026-09-18"),
        ("11.99", "2026-10-18"),
        ("13.99", "2026-11-18"),
    )
    subs.statement(
        "Example Music", ("17.99", "2026-09-02"), ("17.99", "2026-10-02"), ("18.49", "2026-11-02")
    )
    streaming = subs.named("Example Streaming")
    assert (streaming.previous, streaming.minor) == (1199, 1399)
    asked = [q.text for q in subs.instance.chat.questions()]
    assert asked == [RISE]


@pytest.mark.spec("SUB-006.b")
def test_one_question_per_new_amount(subs: Subs) -> None:
    subs.statement(
        "Example Streaming",
        ("11.99", "2026-09-18"),
        ("11.99", "2026-10-18"),
        ("13.99", "2026-11-18"),
    )
    subs.instance.run_job("deadlines")
    subs.instance.run_job("deadlines")
    subs.statement("Example Streaming", ("13.99", "2026-12-18"))

    (question,) = [q for q in subs.instance.chat.questions() if q.text == RISE]
    assert question.answers == ("Keep it", "I'll cancel it")
    assert subs.instance.today.card(f"question:{question.id}") is not None


# ── SUB-007 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("SUB-007.a")
def test_not_a_subscription_then_undo(subs: Subs) -> None:
    subs.statement("Example Gym", *monthly(*STREAMING, amount="30.00"))
    gym = subs.named("Example Gym")
    service = subs.instance.subscriptions

    action = service.answer("alex", DISMISS, gym.item_id)
    assert subs.named("Example Gym").state == DISMISSED
    assert service.listed() == []
    service.undo("alex", action)

    assert subs.named("Example Gym").state == ACTIVE
    with subs.instance.store.session() as session:
        (done,) = session.actions(tool=DISMISS)
    assert done.state is State.UNDONE
    assert done.actor == "user:alex"


@pytest.mark.spec("SUB-007.b")
def test_stopped_until_it_pays_again(subs: Subs) -> None:
    subs.statement("Example Streaming", *monthly(*STREAMING))
    sub = subs.named("Example Streaming")
    subs.instance.subscriptions.answer("alex", STOP, sub.item_id)
    assert subs.named("Example Streaming").state == STOPPED
    assert subs.instance.subscriptions.listed() == []

    subs.statement("Example Streaming", ("13.99", "2026-12-18"))

    assert subs.named("Example Streaming").state == ACTIVE


@pytest.mark.spec("SUB-007.c")
def test_setting_the_dates_of_a_yearly_plan(subs: Subs) -> None:
    subs.statement("Example Insurance", ("589.00", "2025-02-10"), ("612.00", "2026-02-10"))
    sub = subs.named("Example Insurance")

    subs.instance.subscriptions.answer("alex", DATES, sub.item_id, cancel_by="2027-01-10")

    after = subs.named("Example Insurance")
    assert (after.cancel_by, after.cancel_from) == (day("2027-01-10"), "user")
    assert subs.facts(after) == [(CANCEL_BY, "2027-01-10")]
    (todo,) = subs.todos("Last day to cancel: Example Insurance")
    assert todo.due == day("2027-01-10")


def test_new_dates_settle_the_old_todo(subs: Subs) -> None:
    subs.statement("Example Insurance", ("589.00", "2025-02-10"), ("612.00", "2026-02-10"))
    sub = subs.named("Example Insurance")
    service = subs.instance.subscriptions
    service.answer("alex", DATES, sub.item_id, cancel_by="2027-01-10")
    (old,) = subs.todos("Last day to cancel: Example Insurance")

    service.answer("alex", DATES, sub.item_id, cancel_by="2027-01-05")

    (todo,) = subs.todos("Last day to cancel: Example Insurance")
    assert todo.item_id != old.item_id
    assert todo.due == day("2027-01-05")


# ── SUB-010 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("SUB-010.a")
def test_only_internal_effects(subs: Subs) -> None:
    tools = [t for t in subs.instance.assistant.tools.acting() if t.module == "subscriptions"]
    assert {t.name for t in tools} == {
        "subscription.find",
        DISMISS,
        STOP,
        DATES,
        TERMS,
        RENAME,
    }
    assert {t.effect for t in tools} == {Effect.INTERNAL}


# ── SUB-018 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("SUB-018.a")
def test_renamed_found_again_and_undone(subs: Subs) -> None:
    subs.statement("Example Payments", ("7.00", "2024-12-10"), ("7.00", "2025-12-10"))
    sub = subs.named("Example Payments")
    service = subs.instance.subscriptions

    renamed = service.answer("alex", RENAME, sub.item_id, name="  Room   Register ")
    subs.statement("Example Payments", ("7.00", "2026-12-10"))

    found = subs.named("Example Payments")
    assert found.last_paid == day("2026-12-10")
    assert (found.called, found.name) == ("Room Register", "Example Payments")
    assert subs.instance.assistant.action(renamed).actor == "user:alex"
    with pytest.raises(ActionRefused):
        service.answer("alex", RENAME, sub.item_id, name="Room Register")
    service.answer("alex", RENAME, sub.item_id, name="")
    assert subs.named("Example Payments").called == "Example Payments"

    again = service.answer("alex", RENAME, sub.item_id, name="Room Register")
    service.undo("alex", again)
    assert subs.named("Example Payments").called == "Example Payments"


@pytest.mark.spec("SUB-018.c")
def test_its_todos_follow_the_name(subs: Subs) -> None:
    subs.statement("Example Payments", ("7.00", "2024-12-10"), ("7.00", "2025-12-10"))
    sub = subs.named("Example Payments")
    service = subs.instance.subscriptions
    service.answer("alex", RENAME, sub.item_id, name="Room Register")
    service.answer("alex", DATES, sub.item_id, cancel_by="2027-01-05")

    (todo,) = subs.todos("Last day to cancel: Room Register")
    assert todo.due == day("2027-01-05")


def test_a_date_kept_before_the_rename_brings_its_todo_under_the_new_name(subs: Subs) -> None:
    subs.statement("Example Payments", ("7.00", "2024-12-10"), ("7.00", "2025-12-10"))
    sub = subs.named("Example Payments")
    service = subs.instance.subscriptions
    service.answer("alex", DATES, sub.item_id, cancel_by="2027-06-01")
    service.answer("alex", RENAME, sub.item_id, name="Room Register")

    subs.today("2027-05-15")
    subs.instance.run_job("deadlines")

    assert len(subs.todos("Last day to cancel: Room Register")) == 1


# ── LNG-016 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("LNG-016.b")
def test_dutch_todos_and_questions(subs: Subs) -> None:
    subs.instance.set_language("alex", "nl")
    subs.added("2026-09-01", since="2026-08-01")
    subs.statement(
        "Example Streaming",
        ("11.99", "2026-09-18"),
        ("11.99", "2026-10-18"),
        ("13.99", "2026-11-18"),
    )
    subs.contract(
        "Example Energy",
        "Energiecontract",
        "2027-02-01",
        terms={"kind": "energy", "monthly": 14210, "currency": "EUR"},
    )
    subs.contract("Example Daycare", "Opvangcontract", "2027-01-15")
    subs.instance.run_job("deadlines")

    assert {t.title for t in subs.instance.todos.todos()} == {
        "Nieuw abonnement: Example Streaming. Houden?",
        "Aanbiedingen vergelijken: Example Energy, energie",
        "Beslissen over verlengen: Opvangcontract",
    }
    (question,) = subs.instance.chat.questions()
    assert question.text == (
        "Example Streaming ging omhoog van € 11,99 naar € 13,99 per maand. Houden?"
    )
    assert question.answers == ("Houden", "Ik zeg het op")
    subs.instance.chat.pick("alex", question.id, "Houden")
    assert subs.instance.chat.questions() == []
