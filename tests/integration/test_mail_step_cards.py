"""A mail's proposed mailbox steps are one card on Today (BRF-022)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.ports.assistant import State
from autodo.today import YES
from tests.fixtures.triage import LABEL, MARK_READ, MOVE, Triaged, triaged


@pytest.fixture
def t(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as made:
        made.add()
        made.decisions["School closed"] = ("noise", 0.95, "the school is closed on Friday")
        made.deliver("School closed")
        made.sweep()
        made.instance.assistant.request(
            "todo.create", made.household, {"title": "Pay the rent"}, "a letter", propose=True
        )
        yield made


def _states(t: Triaged) -> dict[str, State]:
    return {a.tool: a.state for a in t.actions("School closed")}


@pytest.mark.spec("BRF-022.a")
def test_three_steps_one_card(t: Triaged) -> None:
    assert _states(t) == {LABEL: State.PROPOSED, MARK_READ: State.PROPOSED, MOVE: State.PROPOSED}
    cards = t.instance.today.cards()
    assert len(cards) == 2
    (mail,) = [c for c in cards if c.id.startswith("mailsteps:")]
    assert mail.proposal is not None and mail.proposal.code.startswith("mail_move")
    assert mail.why == "the school is closed on Friday"


@pytest.mark.spec("BRF-022.b")
def test_yes_takes_every_step_and_undo_takes_them_back(t: Triaged) -> None:
    today = t.instance.today
    (card,) = [c for c in today.cards() if c.id.startswith("mailsteps:")]
    today.answer("alex", card.id, YES)
    assert set(_states(t).values()) == {State.APPLIED}
    assert [c.id for c in today.cards() if c.id.startswith("mailsteps:")] == []
    today.undo("alex", card.id)
    assert set(_states(t).values()) == {State.UNDONE}


def test_no_rejects_every_step(t: Triaged) -> None:
    today = t.instance.today
    (card,) = [c for c in today.cards() if c.id.startswith("mailsteps:")]
    today.not_for_me("alex", card.id)
    assert set(_states(t).values()) == {State.REJECTED}
    today.undo("alex", card.id)
    assert set(_states(t).values()) == {State.PROPOSED}


@pytest.mark.spec("BRF-023.a")
def test_a_proposal_links_to_its_mail(t: Triaged) -> None:
    cards = t.instance.today.cards()
    (mail,) = [c for c in cards if c.id.startswith("mailsteps:")]
    (rent,) = [c for c in cards if c is not mail]
    assert mail.goes_to == ("mail", str(t.mail("School closed").item_id))
    assert rent.goes_to is None
