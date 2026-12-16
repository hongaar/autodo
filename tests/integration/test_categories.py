"""Categories of payments: the fixed list, rules first, the AI model for the rest, and a user's
change (finance/categorisation CAT-001 to CAT-004).

Synthetic only: IBANs are made at runtime with the bank code ``FAKE``."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.categories import ADD, SET
from autodo.core.categories import APART, FIXED
from autodo.scopes import ActionRefused
from tests.fixtures.categories import Cats, categorised, entry
from tests.fixtures.subscriptions import Subs, monthly, subscribed
from tests.fixtures.synthetic.camt import fake_iban


@pytest.fixture
def cats(tmp_path: Path) -> Iterator[Cats]:
    with categorised(tmp_path) as found:
        yield found


# ── CAT-001 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("CAT-001.a")
def test_a_new_instance(cats: Cats) -> None:
    found = cats.instance.categories.categories()
    spending = [c.name for c in found if c.spending]
    apart = [c.name for c in found if not c.spending]
    assert spending == [name for _, name in FIXED]
    assert apart == [name for _, name in APART]
    assert not any(cats.instance.categories.is_new(c) for c in found)


@pytest.mark.spec("CAT-001.b")
def test_a_user_adds_one(cats: Cats) -> None:
    cats.today("2026-12-09")
    action = cats.instance.categories.add("alex", "Garden")
    assert cats.instance.assistant.action(action).tool == ADD
    garden = cats.named("Garden")
    assert garden.spending
    assert cats.instance.categories.is_new(garden)
    with pytest.raises(ActionRefused):
        cats.instance.categories.add("alex", "garden")
    cats.today("2027-01-02")
    assert not cats.instance.categories.is_new(cats.named("Garden"))


# ── CAT-002 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("CAT-002.a")
def test_between_your_own_accounts(cats: Cats) -> None:
    savings = fake_iban()
    cats.statement(entry("10.00", "2026-11-30", "Opening"), account=savings)
    (moved,) = cats.statement(entry("-300.00", "2026-12-01", "Savings", savings))
    assert cats.category_of(moved) == ("Between your accounts", "own")
    with cats.instance.store.session() as session:
        assert [a for a in session.list_attempts() if a.workload == "ledger.categorise"] == []


@pytest.mark.spec("CAT-002.b")
def test_a_remembered_choice(cats: Cats) -> None:
    (first,) = cats.statement(entry("-41.00", "2026-11-28", "Supermarkt Groen"))
    cats.instance.categories.set("alex", first, cats.named("Groceries").id)
    (later,) = cats.statement(entry("-58.12", "2026-12-07", "SUPERMARKT GROEN 12"))
    assert cats.category_of(later) == ("Groceries", "rule")


@pytest.mark.spec("CAT-002.c")
def test_a_plans_kind(tmp_path: Path) -> None:
    with subscribed(tmp_path) as subs:
        _energy_plan(subs)
        sub = subs.named("Example Energy")
        assert sub.kind == "energy"
        txs = subs.instance.subscriptions.payments(sub)
        placed = subs.instance.categories.placed([t.item_id for t in txs])
        assert {(c.name, p.source) for c, p in placed.values()} == {("Energy and water", "plan")}


def _energy_plan(subs: Subs) -> None:
    subs.contract(
        "Example Energy",
        "Example Energy, contract",
        "2027-06-01",
        terms={"kind": "energy", "after": "monthly", "monthly": 14210, "currency": "EUR"},
    )
    days = ("2026-09-08", "2026-10-08", "2026-11-08")
    subs.statement("Example Energy", *monthly(*days, amount="142.10"))
    subs.instance.categories.place_all("test: look again")


@pytest.mark.spec("CAT-002.d")
def test_money_in(cats: Cats) -> None:
    (salary,) = cats.statement(entry("2950.00", "2026-11-25", "Example Employer"))
    assert cats.category_of(salary) == ("Income", "income")


# ── CAT-003 ─────────────────────────────────────────────────────────────────────
@pytest.mark.spec("CAT-003.a")
def test_one_batch_redacted(cats: Cats) -> None:
    model = cats.model({"Example Pizzeria": "Eating out", "[NAME_1]": "Gifts and giving"}, "cloud")
    cats.rig.hide("J. de Vries")
    iban = fake_iban()
    pizza, person = cats.statement(
        entry("-48.50", "2026-12-06", "Example Pizzeria", text="Card payment"),
        entry("-25.00", "2026-12-06", "J. de Vries", text=f"Gift to {iban}"),
    )
    (request,) = [r for r in model.received if r.workload == "ledger.categorise"]
    sent = request.input_json
    assert "Example Pizzeria" in sent
    for secret in ("J. de Vries", iban, "48.50", "48,50", "25.00"):
        assert secret not in sent
    assert cats.category_of(pizza) == ("Eating out", "model")
    assert cats.category_of(person) is not None
    assert cats.category_of(person)[1] == "model"  # type: ignore[index]


@pytest.mark.spec("CAT-003.b")
def test_a_new_category_from_the_model(cats: Cats) -> None:
    cats.today("2026-12-09")
    cats.model({"Example Vet": "Pets"})
    (vet,) = cats.statement(entry("-64.50", "2026-12-04", "Example Vet"))
    pets = cats.named("Pets")
    assert pets.origin == "model"
    assert cats.instance.categories.is_new(pets)
    assert cats.category_of(vet) == ("Pets", "model")


@pytest.mark.spec("CAT-003.c")
def test_no_ai_model(cats: Cats) -> None:
    (pizza,) = cats.statement(entry("-48.50", "2026-12-06", "Example Pizzeria"))
    assert cats.category_of(pizza) is None
    cats.model({"Example Pizzeria": "Eating out"})
    cats.statement(entry("-12.00", "2026-12-07", "Example Bakery"))
    assert cats.category_of(pizza) == ("Eating out", "model")


# ── CAT-004 ─────────────────────────────────────────────────────────────────────
def _three_groceries(cats: Cats) -> list[int]:
    cats.model({"Supermarkt Groen": "Groceries"})
    return cats.statement(
        entry("-41.00", "2026-11-14", "Supermarkt Groen"),
        entry("-38.75", "2026-11-28", "Supermarkt Groen"),
        entry("-58.12", "2026-12-07", "Supermarkt Groen"),
    )


@pytest.mark.spec("CAT-004.a")
def test_every_payment_to_the_same_name(cats: Cats) -> None:
    ids = _three_groceries(cats)
    assert {cats.category_of(i) for i in ids} == {("Groceries", "model")}
    action = cats.instance.categories.set("alex", ids[0], cats.named("Eating out").id)
    assert cats.instance.assistant.action(action).tool == SET
    assert {cats.category_of(i) for i in ids} == {("Eating out", "user")}
    (later,) = cats.statement(entry("-20.00", "2026-12-08", "Supermarkt Groen"))
    assert cats.category_of(later) == ("Eating out", "rule")


@pytest.mark.spec("CAT-004.b")
def test_undo(cats: Cats) -> None:
    ids = _three_groceries(cats)
    action = cats.instance.categories.set("alex", ids[0], cats.named("Eating out").id)
    cats.instance.categories.undo("alex", action)
    assert {cats.category_of(i) for i in ids} == {("Groceries", "model")}
    with cats.instance.store.session() as session:
        assert session.category_rules() == {}


def test_a_new_category_by_hand_goes_on_undo(cats: Cats) -> None:
    ids = _three_groceries(cats)
    action = cats.instance.categories.set("alex", ids[0], None, new="Market")
    assert cats.category_of(ids[0]) == ("Market", "user")
    cats.instance.categories.undo("alex", action)
    assert [c for c in cats.instance.categories.categories() if c.name == "Market"] == []
