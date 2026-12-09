"""The scope tree, removal, charters, modules and the item header.

SCP-001.b/c, SCP-002.a/b, SCP-003.a/b, SCP-004.a/b, SCP-006.a.
"""

from __future__ import annotations

import pytest

from autodo.core.scopes.modules import Module
from autodo.ports.scopes import ScopeMissing
from autodo.scopes import ActionRefused
from tests.fixtures.llm import Rig
from tests.fixtures.scopes import summaries, svc


@pytest.mark.spec("SCP-001.b")
def test_cycles_are_refused(rig: Rig) -> None:
    s = svc(rig)
    household = s.add_scope("alex", "Household", None)
    garden = s.add_scope("alex", "Garden", household.id)
    with pytest.raises(
        ActionRefused, match="cannot move under itself or one of the areas inside it"
    ):
        s.move_scope("alex", household.id, garden.id)
    with pytest.raises(ActionRefused, match="cannot move under itself"):
        s.move_scope("alex", household.id, household.id)
    assert s.scope(household.id).parent_id is None
    assert s.scope(garden.id).parent_id == household.id


@pytest.mark.spec("SCP-001.c")
@pytest.mark.parametrize(
    ("name", "problem"),
    [("household", "already exists"), ("", "needs a name"), ("x" * 81, "at most 80")],
)
def test_invalid_names_are_refused(rig: Rig, name: str, problem: str) -> None:
    s = svc(rig)
    s.add_scope("alex", "Household", None)
    with pytest.raises(ActionRefused, match=problem):
        s.add_scope("alex", name, None)
    assert [x.name for x in s.scopes()] == ["Household"]


@pytest.mark.spec("SCP-002.a")
def test_a_scope_in_use_is_not_removed(rig: Rig) -> None:
    s = svc(rig)
    household = s.add_scope("alex", "Household", None)
    s.add_scope("alex", "Garden", household.id)
    for text in ("Bin day is Tuesday", "The boiler was serviced in May", "Four people live here"):
        s.add_fact("alex", household.id, text)
    with pytest.raises(ActionRefused, match="has 1 area inside it and 3 items"):
        s.remove_scope("alex", household.id)
    assert s.scope(household.id).name == "Household"


@pytest.mark.spec("SCP-002.b")
def test_an_empty_scope_is_removed(rig: Rig) -> None:
    s = svc(rig)
    garden = s.add_scope("alex", "Garden", None)
    deleted = s.add_fact("alex", garden.id, "A fact that is deleted again")
    s.delete("alex", deleted)
    s.remove_scope("alex", garden.id)
    assert s.scopes() == []
    assert "alex removed the scope Garden" in summaries(rig)


@pytest.mark.spec("SCP-003.a")
def test_editing_the_charter(rig: Rig) -> None:
    s = svc(rig)
    bv = s.add_scope("alex", "Example BV", None)
    text = "Dutch BV, quarterly BTW, trades as Example Trading"
    s.set_charter("alex", bv.id, text)
    assert f"Charter: {text}" in s.context(bv.id).text
    events = [e for e in summaries(rig) if "charter of Example BV" in e]
    assert events == ["alex saved version 1 of the charter of Example BV"]
    with rig.instance.store.session() as session:
        latest = session.list_events(0, 1)[0]
    assert latest.actor == "user:alex"


@pytest.mark.spec("SCP-003.b")
def test_earlier_versions_are_kept(rig: Rig) -> None:
    s = svc(rig)
    bv = s.add_scope("alex", "Example BV", None)
    s.set_charter("alex", bv.id, "Dutch BV")
    rig.claimed.clock.advance(minutes=5)
    s.set_charter("sam", bv.id, "Dutch BV, quarterly BTW")
    versions = s.charter_versions(bv.id)
    assert [(v.version, v.saved_by, v.text) for v in versions] == [
        (2, "user:sam", "Dutch BV, quarterly BTW"),
        (1, "user:alex", "Dutch BV"),
    ]
    assert versions[0].saved_at > versions[1].saved_at


def _two_modules(rig: Rig) -> tuple[int, int]:
    s = svc(rig)
    s.modules.register(Module("alpha", "A test module"))
    s.modules.register(Module("beta", "Another test module"))
    household = s.add_scope("alex", "Household", None)
    garden = s.add_scope("alex", "Garden", household.id)
    s.set_modules("alex", household.id, inherit=False, names=["alpha"])
    return household.id, garden.id


@pytest.mark.spec("SCP-004.a")
def test_a_child_inherits_its_parents_modules(rig: Rig) -> None:
    household, garden = _two_modules(rig)
    enabled = svc(rig).enabled_modules(garden)
    assert enabled.modules == ("alpha",)
    assert enabled.from_scope == household


@pytest.mark.spec("SCP-004.b")
def test_a_child_overrides(rig: Rig) -> None:
    household, garden = _two_modules(rig)
    s = svc(rig)
    s.set_modules("alex", garden, inherit=False, names=["beta"])
    assert s.enabled_modules(garden).modules == ("beta",)
    assert s.enabled_modules(household).modules == ("alpha",)
    assert "alex set Garden to enable beta" in summaries(rig)
    with pytest.raises(ActionRefused, match="no module gamma"):
        s.set_modules("alex", garden, inherit=False, names=["gamma"])


@pytest.mark.spec("SCP-006.a")
def test_an_item_without_a_scope_is_refused(rig: Rig) -> None:
    s = svc(rig)
    gone = s.add_scope("alex", "Gone", None)
    s.remove_scope("alex", gone.id)
    with rig.instance.store.session() as session:
        before = session.count_items(gone.id)
    for scope_id in (gone.id, 999, None):
        with pytest.raises(ScopeMissing):
            s.add_item("user:alex", scope_id, "test", "A synthetic item", "test")  # type: ignore[arg-type]
    with rig.instance.store.session() as session:
        assert session.count_items(gone.id) == before == 0
        assert session.get_item(1) is None
