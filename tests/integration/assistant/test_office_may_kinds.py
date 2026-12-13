"""Kinds of action, how much I do on my own, and their levels (change ``do-it-tell-me-after``).

AUT-006.a-d, AUT-007.a-d, AUT-008.a/b, AUT-009.a/b, AUT-010.a-e, AUT-011.a/b.
"""

from __future__ import annotations

import dataclasses

import pytest

from autodo.assistant import LOCKED, STEPPED_DOWN
from autodo.core.assistant.tools import (
    DeclarationRejected,
    KindLevel,
    Level,
    Place,
    Sureness,
    Trust,
)
from autodo.core.scopes.modules import Module
from autodo.ports.assistant import ASSISTANT, State
from autodo.receipt import Receipt
from autodo.scopes import ActionRefused
from tests.fixtures.assistant import item, level, scope, svc
from tests.fixtures.llm import Rig
from tests.fixtures.scopes import events, line
from tests.fixtures.synthetic.assistant import EXAMPLE


def advance(rig: Rig) -> None:
    rig.claimed.clock.advance(seconds=1)


def kind(rig: Rig, name: str) -> tuple[KindLevel, bool]:
    row = svc(rig).kind(svc(rig).tool(name))
    return row.level, row.by_hand


def file(rig: Rig, scope_id: int, item_id: int, folder: str = "Energy") -> str:
    done = svc(rig).request(
        "example.file", scope_id, {"item_id": item_id, "folder": folder}, "It is a bill."
    )
    return done.state


def rename(rig: Rig, scope_id: int, item_id: int, name: str = "scan") -> int:
    done = svc(rig).request(
        "example.rename", scope_id, {"item_id": item_id, "tag": name}, "The scan has no name."
    )
    assert done.state == "proposed"
    return done.action_id or 0


# ── AUT-008 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("AUT-008.a")
def test_a_kind_is_declared(rig: Rig) -> None:
    tool = svc(rig).tool("example.file")
    assert (tool.place, tool.name_code, tool.sureness) == (
        Place.PAPERS,
        "file_paper",
        Sureness.SURE,
    )
    assert "example.file" in [r.tool.name for r in svc(rig).kinds()]
    assert "example.tag" not in [r.tool.name for r in svc(rig).kinds()]


@pytest.mark.spec("AUT-008.b")
def test_an_unknown_place_is_refused(rig: Rig) -> None:
    dig = dataclasses.replace(EXAMPLE.tools[1], name="garden.dig", place="garden")  # pyright: ignore[reportArgumentType]
    with pytest.raises(DeclarationRejected, match=r"garden\.dig declares the unknown place garden"):
        svc(rig).declare(Module("garden", "A synthetic module.", tools=(dig,)))


# ── AUT-009 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("AUT-009.a", "AUT-009.b")
def test_the_setting(rig: Rig) -> None:
    assert svc(rig).trust() is Trust.WHEN_SURE
    svc(rig).set_trust("alex", "ask_first")
    assert svc(rig).trust() is Trust.ASK_FIRST
    latest = events(rig)[0]
    assert latest.actor == "user:alex"
    assert line(latest) == "autonomy.trust old_trust=when_sure trust=ask_first"


# ── AUT-010 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("AUT-010.a")
def test_the_setting_decides(rig: Rig) -> None:
    seen: list[tuple[KindLevel, KindLevel]] = []
    for trust in ("when_sure", "whenever_can", "ask_first"):
        svc(rig).set_trust("alex", trust)
        seen.append((kind(rig, "example.file")[0], kind(rig, "example.rename")[0]))
    ask, do = KindLevel.ASK, KindLevel.DO
    assert seen == [(do, ask), (do, do), (ask, ask)]


@pytest.mark.spec("AUT-010.b")
def test_set_by_hand_wins(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    svc(rig).set_kind("alex", "example.file", "ask")
    svc(rig).set_trust("alex", "whenever_can")
    assert file(rig, household.id, letter) == "proposed"
    with rig.instance.store.session() as session:
        assert session.get_setting(f"example.folder:{letter}") is None


@pytest.mark.spec("AUT-010.c")
def test_irreversible_kinds_always_ask(rig: Rig) -> None:
    svc(rig).set_trust("alex", "whenever_can")
    with pytest.raises(ActionRefused, match=LOCKED):
        svc(rig).set_kind("alex", "example.send", "do")
    assert kind(rig, "example.send") == (KindLevel.ASK, False)
    household = scope(rig)
    assert svc(rig).request("example.send", household.id, {}, "Send it.").state == "proposed"


@pytest.mark.spec("AUT-010.d", "AUT-013.c")
def test_an_area_overrides_the_setting(rig: Rig) -> None:
    household = scope(rig)
    business = scope(rig, "Business")
    level(rig, business.id, "example.file", "suggest")
    assert file(rig, business.id, item(rig, business.id)) == "proposed"
    assert file(rig, household.id, item(rig, household.id)) == "applied"


@pytest.mark.spec("AUT-010.e", "AUT-013.d")
def test_without_an_override_the_setting_decides(rig: Rig) -> None:
    household = scope(rig)

    def row() -> tuple[Level, str]:
        found = next(r for r in svc(rig).levels(household.id) if r.tool.name == "example.file")
        return found.level, found.origin

    assert row() == (Level.ACT_WITH_UNDO, "default")
    svc(rig).set_trust("alex", "ask_first")
    assert row() == (Level.SUGGEST, "default")


# ── AUT-011 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("AUT-011.a")
def test_a_whole_place_at_once(rig: Rig) -> None:
    mail = [r.tool.name for r in svc(rig).kinds() if r.tool.place is Place.MAIL]
    examples = [name for name in mail if name.startswith("example.")]
    assert examples == ["example.flag", "example.send", "example.sort"]
    svc(rig).set_trust("alex", "whenever_can")

    def entries() -> int:
        return sum(
            e.code.startswith("autonomy.kind")
            and e.facts["tool"] in {"flag_mail", "sort_mail", "send_reply"}
            for e in events(rig)
        )

    before = entries()
    svc(rig).set_place("alex", "mail", "ask")
    assert kind(rig, "example.flag") == (KindLevel.ASK, True)
    assert kind(rig, "example.sort") == (KindLevel.ASK, True)
    assert kind(rig, "example.send") == (KindLevel.ASK, False)
    assert svc(rig).tool("example.send").locked
    assert entries() - before == 2


@pytest.mark.spec("AUT-011.b")
def test_reset(rig: Rig) -> None:
    svc(rig).set_kind("alex", "example.rename", "do")
    assert kind(rig, "example.rename") == (KindLevel.DO, True)
    svc(rig).set_kind("alex", "example.rename", None)
    assert kind(rig, "example.rename") == (KindLevel.ASK, False)


# ── AUT-006 ─────────────────────────────────────────────────────────────────
def _approve(rig: Rig, scope_id: int, letter: int, n: int, edit_last: bool = False) -> None:
    for i in range(n):
        action_id = rename(rig, scope_id, letter, f"scan-{i}")
        edited = {"item_id": letter, "tag": "edited"} if edit_last and i == n - 1 else None
        svc(rig).approve("alex", action_id, edited)


def offered(rig: Rig, name: str = "example.rename") -> bool:
    return svc(rig).kind(svc(rig).tool(name)).offered


@pytest.mark.spec("AUT-006.a")
def test_ten_approvals_make_an_offer(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    _approve(rig, household.id, letter, 9)
    assert not offered(rig)
    _approve(rig, household.id, letter, 1)
    assert offered(rig)
    assert svc(rig).proposal_cards() == []
    assert kind(rig, "example.rename") == (KindLevel.ASK, False)
    svc(rig).answer_offer("alex", "example.rename", accept=True)
    assert kind(rig, "example.rename") == (KindLevel.DO, True)
    assert not offered(rig)


@pytest.mark.spec("AUT-006.b")
def test_an_edit_breaks_the_run(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    _approve(rig, household.id, letter, 10, edit_last=True)
    _approve(rig, household.id, letter, 9)
    assert not offered(rig)


@pytest.mark.spec("AUT-006.c")
def test_declining_restarts_the_count(rig: Rig) -> None:
    household = scope(rig)
    letter = item(rig, household.id)
    _approve(rig, household.id, letter, 10)
    svc(rig).answer_offer("alex", "example.rename", accept=False)
    assert not offered(rig)
    advance(rig)
    _approve(rig, household.id, letter, 9)
    assert not offered(rig)
    _approve(rig, household.id, letter, 1)
    assert offered(rig)


@pytest.mark.spec("AUT-006.d")
def test_irreversible_kinds_are_never_offered(rig: Rig) -> None:
    household = scope(rig)
    for _ in range(10):
        done = svc(rig).request("example.send", household.id, {}, "Send the reply.")
        svc(rig).approve("alex", done.action_id or 0)
    assert not offered(rig, "example.send")


# ── AUT-007 ─────────────────────────────────────────────────────────────────
def _filed(rig: Rig, scope_id: int, n: int) -> list[str]:
    lines: list[str] = []
    for i in range(n):
        letter = item(rig, scope_id, f"Synthetic bill {i}")
        done = svc(rig).request(
            "example.file", scope_id, {"item_id": letter, "folder": "Energy"}, "A bill."
        )
        assert done.state == "applied"
        lines.append(f"a{done.action_id}")
    return lines


def _put_back(rig: Rig, lines: list[str]) -> None:
    for one in lines:
        Receipt(rig.instance).put_back("alex", one)


def _steps(rig: Rig) -> list[str]:
    return [line.id for line in Receipt(rig.instance).lines() if line.code == STEPPED_DOWN]


@pytest.mark.spec("AUT-007.a", "AUT-007.b")
def test_three_put_backs_lower_the_kind(rig: Rig) -> None:
    household = scope(rig)
    advance(rig)
    lines = _filed(rig, household.id, 10)
    _put_back(rig, lines[-3:])
    row = svc(rig).kind(svc(rig).tool("example.file"))
    assert (row.level, row.stepped_down, row.by_hand) == (KindLevel.ASK, True, True)
    latest = next(e for e in events(rig) if e.kind == STEPPED_DOWN)
    assert latest.actor == ASSISTANT
    assert len(_steps(rig)) == 1
    _put_back(rig, lines[:3])
    assert kind(rig, "example.file")[0] is KindLevel.ASK
    assert len(_steps(rig)) == 1


@pytest.mark.spec("AUT-007.c")
def test_reset_after_stepping_down(rig: Rig) -> None:
    household = scope(rig)
    advance(rig)
    lines = _filed(rig, household.id, 10)
    _put_back(rig, lines[-3:])
    advance(rig)
    svc(rig).set_kind("alex", "example.file", None)
    assert kind(rig, "example.file") == (KindLevel.DO, False)
    _put_back(rig, lines[:3])
    assert kind(rig, "example.file") == (KindLevel.DO, False)


@pytest.mark.spec("AUT-007.d")
def test_an_area_override_steps_down_in_its_area(rig: Rig) -> None:
    household = scope(rig)
    business = scope(rig, "Business")
    level(rig, business.id, "example.file", "act_with_undo")
    advance(rig)
    lines = _filed(rig, business.id, 10)
    _put_back(rig, lines[-3:])
    with rig.instance.store.session() as session:
        found = {r.scope_id: r.level for r in session.autonomy("example.file")}
    assert found == {business.id: "suggest"}
    row = svc(rig).kind(svc(rig).tool("example.file"))
    assert (row.level, row.stepped_down) == (KindLevel.DO, False)
    assert file(rig, household.id, item(rig, household.id)) == "applied"
    assert svc(rig).action(int(lines[0][1:])).state is State.APPLIED
