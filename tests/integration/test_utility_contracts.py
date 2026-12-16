"""Energy, phone and internet contracts on their plan: the terms read from the paper, a contract
that makes its plan, Compare offers, a phone paid off, who a contract is for, and changing the
contract (finance/subscriptions SUB-011 to SUB-016, documents/archive ARC-004.b).

Synthetic only: IBANs are made at runtime with the bank code ``FAKE``."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from autodo.core.archive.fields import CONTRACT_END
from autodo.core.assistant.links import ABOUT
from autodo.core.subscriptions import ACTIVE, DEVICE_PAID_OFF, FIXED_UNTIL, MONTH
from autodo.ports.todos import TodoState
from autodo.subscriptions import CONTRACT_OF, TERMS
from tests.fixtures.followups import at
from tests.fixtures.site import make_site
from tests.fixtures.subscriptions import Subs, day, monthly, subscribed
from tests.fixtures.synthetic.pdf import pdf
from tests.fixtures.triage import Triaged, triaged

ENERGY: dict[str, Any] = {
    "kind": "energy",
    "notice": "30 days",
    "after": "monthly",
    "monthly": 14210,
    "currency": "EUR",
    "for": ["Home"],
}
MONTHS = ("2026-09-08", "2026-10-08", "2026-11-08")


@pytest.fixture
def subs(tmp_path: Path) -> Iterator[Subs]:
    with subscribed(tmp_path) as found:
        yield found


@pytest.fixture
def t(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as found:
        found.add(tidy=False)
        make_site(found.instance, found.rig.claimed.clock)
        yield found


def _file(t: Triaged, name: str, fields: dict[str, Any]) -> int:
    subject = f"Your {name}"
    t.decisions[subject] = ("document", 0.9, "a document to keep")
    t.fields[name] = fields
    t.deliver(subject, attachments=((name, "application/pdf", pdf("Contract", name)),))
    t.sweep()
    (found,) = t.instance.archive.documents_from(t.mail(subject).item_id)
    return found.item_id


def _terms(t: Triaged, document: int) -> dict[str, Any] | None:
    with t.instance.store.session() as session:
        return session.extracted_terms(document)


def _facts(subs: Subs, key: str) -> list[str]:
    with subs.instance.store.session() as session:
        return sorted(f.value or "" for f in session.keyed_facts() if f.fact_key == key)


def energy(subs: Subs, end: str = "2027-02-01", **terms: Any) -> int:
    return subs.contract(
        "Example Energy", "Example Energy, energy contract", end, {**ENERGY, **terms}
    )


# ── SUB-011 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("SUB-011.a")
def test_an_energy_contracts_terms(t: Triaged) -> None:
    before = len(t.file_requests)
    document = _file(
        t,
        "energy-contract.pdf",
        {
            "type": "contract",
            "title": "Energy contract",
            "counterparty": "Example Energy",
            "end_date": "2027-02-01",
            "contract_kind": "energy",
            "notice": "30 days",
            "after_term": "monthly",
            "monthly_amount": "142.10",
            "monthly_currency": "EUR",
            "for": ["Home"],
        },
    )
    assert _terms(t, document) == {
        "kind": "energy",
        "notice": "30 days",
        "after": "monthly",
        "monthly": 14210,
        "currency": "EUR",
        "for": ["Home"],
    }
    assert len(t.file_requests) == before + 1


@pytest.mark.spec("SUB-011.b")
def test_a_bad_value_is_dropped_alone(t: Triaged) -> None:
    document = _file(
        t,
        "phone-contract.pdf",
        {
            "type": "contract",
            "title": "Phone contract",
            "contract_kind": "phone",
            "device_paid_off": "soon",
            "monthly_amount": "25,0,0",
        },
    )
    assert _terms(t, document) == {"kind": "phone"}
    found = t.instance.archive.document(document)
    assert (found.doc_type, found.review) == ("contract", None)


@pytest.mark.spec("SUB-011.c")
def test_a_policy_counts_as_an_insurance_contract(subs: Subs) -> None:
    subs.statement("Example Insurance", ("589.00", "2025-02-10"), ("612.00", "2026-02-10"))
    paper = subs.contract(
        "Example Insurance", "Example Insurance, car", "2027-02-10", doc_type="policy"
    )
    sub = subs.named("Example Insurance")
    assert sub.kind == "insurance"
    assert (sub.renews_on, sub.renews_from) == (day("2027-02-10"), "paper")
    assert subs.instance.subscriptions.contracts(sub) == [paper]
    assert _facts(subs, CONTRACT_END) == ["2027-02-10"]


# ── ARC-004.b ───────────────────────────────────────────────────────────────────
@pytest.mark.spec("ARC-004.b")
def test_an_energy_contract_gets_no_renewal_deadline(t: Triaged) -> None:
    t.rig.claimed.clock.now = at("2027-01-15")
    _file(
        t,
        "energy.pdf",
        {
            "type": "contract",
            "title": "Energy",
            "end_date": "2027-03-01",
            "contract_kind": "energy",
        },
    )
    with t.instance.store.session() as session:
        assert [f for f in session.keyed_facts() if f.fact_key == CONTRACT_END] == []


# ── SUB-012 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("SUB-012.a")
def test_the_paper_comes_first(subs: Subs) -> None:
    paper = energy(subs)
    (sub,) = subs.all()
    assert (sub.name, sub.state, sub.cadence, sub.minor, sub.currency) == (
        "Example Energy",
        ACTIVE,
        MONTH,
        14210,
        "EUR",
    )
    assert subs.instance.subscriptions.contracts(sub) == [paper]
    assert subs.instance.subscriptions.payments(sub) == []

    subs.statement("EXAMPLE ENERGY", *monthly(*MONTHS, amount="142.10"))

    (after,) = subs.all()
    assert after.item_id == sub.item_id
    assert len(subs.instance.subscriptions.payments(after)) == 3


@pytest.mark.spec("SUB-012.b")
def test_the_payments_come_first(subs: Subs) -> None:
    subs.statement("Example Mobile", *monthly(*MONTHS, amount="25.00"))
    paper = subs.contract(
        "Example Mobile", "Example Mobile, phone", "2027-04-22", {"kind": "phone", "monthly": 2500}
    )
    (sub,) = subs.all()
    assert (sub.name, sub.kind) == ("Example Mobile", "phone")
    assert subs.instance.subscriptions.contracts(sub) == [paper]


# ── SUB-013 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("SUB-013.a")
def test_before_the_fixed_term_ends(subs: Subs) -> None:
    energy(subs)
    subs.instance.run_job("deadlines")

    (todo,) = subs.todos("Compare offers: Example Energy, energy")
    assert todo.due == day("2027-02-01")
    assert [t for t in subs.instance.todos.todos() if t.title.startswith("Decide on renewal")] == []
    assert _facts(subs, CONTRACT_END) == []


@pytest.mark.spec("SUB-013.b")
def test_energy_that_runs_on_once_a_year(subs: Subs) -> None:
    subs.today("2027-02-20")
    energy(subs, end="2025-04-01")
    subs.instance.run_job("deadlines")
    assert _facts(subs, FIXED_UNTIL) == ["2027-04-01"]
    (todo,) = subs.todos("Compare offers: Example Energy, energy")
    assert todo.due == day("2027-04-01")

    subs.today("2027-04-02")
    subs.instance.subscriptions.check()

    assert _facts(subs, FIXED_UNTIL) == ["2028-04-01"]


@pytest.mark.spec("SUB-013.c")
def test_internet_that_runs_on_gets_none(subs: Subs) -> None:
    subs.contract(
        "Example Cable",
        "Example Cable, internet",
        "2024-03-01",
        {"kind": "internet", "after": "monthly", "monthly": 6150, "currency": "EUR"},
    )
    subs.instance.subscriptions.check()
    subs.instance.run_job("deadlines")

    assert _facts(subs, FIXED_UNTIL) == []
    (sub,) = subs.all()
    assert subs.instance.todos.following(sub.item_id) == []


# ── SUB-014 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("SUB-014.a")
def test_one_todo_before_it_is_paid_off(subs: Subs) -> None:
    subs.today("2027-03-25")
    subs.contract(
        "Example Mobile",
        "Example Mobile, phone",
        "2027-04-22",
        {"kind": "phone", "monthly": 2500, "currency": "EUR", "device_paid_off": "2027-04-22"},
    )
    subs.instance.run_job("deadlines")
    subs.instance.run_job("deadlines")

    assert _facts(subs, DEVICE_PAID_OFF) == ["2027-04-22"]
    (todo,) = subs.todos("Phone paid off, consider SIM-only: Example Mobile, phone")
    assert todo.due == day("2027-04-22")


# ── SUB-015 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("SUB-015.a")
def test_a_phone_for_sam_energy_for_the_house(subs: Subs) -> None:
    sam = subs.instance.subjects.create("user:alex", subs.household, "Sam", "person")
    subs.contract(
        "Example Mobile",
        "Example Mobile, phone",
        "2027-04-22",
        {"kind": "phone", "monthly": 2500, "currency": "EUR", "for": ["sam"]},
    )
    paper = energy(subs)

    phone, power = subs.named("Example Mobile"), subs.named("Example Energy")
    about = subs.instance.subjects.about
    assert [s.item_id for s in about(phone.item_id)] == [sam]
    (home,) = about(power.item_id)
    assert home.name == "Home" and home.scope_id == subs.household
    assert [s.item_id for s in about(paper)] == [home.item_id]
    (action,) = [a for a in _terms_actions(subs) if a.result and a.result.get("subjects")]
    assert "energy contract" in (action.reason or "")


def _terms_actions(subs: Subs) -> list[Any]:
    with subs.instance.store.session() as session:
        return [a for a in session.actions(limit=100) if a.tool == TERMS]


# ── SUB-016 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("SUB-016.a")
def test_a_later_end_then_undo(subs: Subs) -> None:
    energy(subs)
    sub = subs.named("Example Energy")
    (old,) = subs.todos("Compare offers: Example Energy, energy")
    service = subs.instance.subscriptions

    action = service.answer("alex", TERMS, sub.item_id, fixed_until="2027-06-01")

    assert _facts(subs, FIXED_UNTIL) == ["2027-06-01"]
    assert subs.todos("Compare offers: Example Energy, energy") == []
    assert subs.instance.todos.todo(old.item_id).state is not TodoState.OPEN
    after = subs.named("Example Energy")
    assert (after.fixed_until, after.fixed_from) == (day("2027-06-01"), "user")

    service.undo("alex", action)

    assert _facts(subs, FIXED_UNTIL) == ["2027-02-01"]
    assert subs.named("Example Energy").fixed_until == day("2027-02-01")
    actors = {a.actor for a in _terms_actions(subs) if a.id == action}
    assert actors == {"user:alex"}


def test_the_contract_is_related_once(subs: Subs) -> None:
    paper = energy(subs)
    sub = subs.named("Example Energy")
    subs.instance.subscriptions.after_filing(paper)
    with subs.instance.store.session() as session:
        assert session.find_link(paper, sub.item_id, CONTRACT_OF) is not None
    assert len(subs.all()) == 1
    assert [s.name for s in subs.instance.subjects.about(sub.item_id)] == ["Home"]
    assert subs.instance.todos.following(sub.item_id) != []
    assert ABOUT
