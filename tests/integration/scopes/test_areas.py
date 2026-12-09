"""Flat areas, the default area, removal, charters, modules and the item header.

SCP-002.a/b/c, SCP-003.a/b, SCP-011.a/b/d, SCP-013.a/b, SCP-014.a, SCP-006.a.
"""

from __future__ import annotations

import pytest

from autodo.core.scopes.modules import Module
from autodo.ports.scopes import ScopeMissing
from autodo.scopes import ActionRefused
from tests.fixtures.llm import Rig
from tests.fixtures.scopes import events, summaries, svc


@pytest.mark.spec("SCP-011.a")
def test_a_fresh_instance_has_household(rig: Rig) -> None:
    areas = svc(rig).scopes()
    assert [(a.name, a.is_default) for a in areas] == [("Household", True)]
    created = [e for e in events(rig) if e.summary == "alex created the area Household"]
    assert [e.actor for e in created] == ["user:alex"]


@pytest.mark.spec("SCP-011.b")
def test_renaming_the_default_area(rig: Rig) -> None:
    s = svc(rig)
    s.rename_scope("alex", s.default_area().id, "Home")
    assert [(a.name, a.is_default) for a in s.scopes()] == [("Home", True)]


@pytest.mark.spec("SCP-011.d")
def test_another_default(rig: Rig) -> None:
    s = svc(rig)
    household = s.default_area()
    bv = s.add_scope("alex", "Example BV")
    assert not bv.is_default
    s.set_default("alex", bv.id)
    assert s.default_area().id == bv.id
    assert not s.scope(household.id).is_default
    assert "alex made Example BV the default area" in summaries(rig)


@pytest.mark.spec("SCP-013.a")
def test_creating_areas(rig: Rig) -> None:
    s = svc(rig)
    s.add_scope("alex", "Example BV")
    s.add_scope("alex", "Garden")
    assert sorted(a.name for a in s.areas()) == ["Example BV", "Garden", "Household"]
    made = [e for e in events(rig) if e.summary.startswith("alex created the area ")]
    assert [(e.summary, e.actor) for e in made][-2:] == [
        ("alex created the area Example BV", "user:alex"),
        ("alex created the area Garden", "user:alex"),
    ]


@pytest.mark.spec("SCP-013.b")
@pytest.mark.parametrize(
    ("name", "problem"),
    [("household", "already exists"), ("", "needs a name"), ("x" * 81, "at most 80")],
)
def test_invalid_names_are_refused(rig: Rig, name: str, problem: str) -> None:
    s = svc(rig)
    s.default_area()
    with pytest.raises(ActionRefused, match=problem):
        s.add_scope("alex", name)
    assert [x.name for x in s.scopes()] == ["Household"]


@pytest.mark.spec("SCP-002.a")
def test_a_scope_in_use_is_not_removed(rig: Rig) -> None:
    s = svc(rig)
    bv = s.add_scope("alex", "Example BV")
    for text in ("Bin day is Tuesday", "The boiler was serviced in May", "Four people live here"):
        s.add_fact("alex", bv.id, text)
    with pytest.raises(ActionRefused, match="Example BV has 3 items"):
        s.remove_scope("alex", bv.id)
    assert s.scope(bv.id).name == "Example BV"


@pytest.mark.spec("SCP-002.b")
def test_an_empty_scope_is_removed(rig: Rig) -> None:
    s = svc(rig)
    garden = s.add_scope("alex", "Garden")
    deleted = s.add_fact("alex", garden.id, "A fact that is deleted again")
    s.delete("alex", deleted)
    s.remove_scope("alex", garden.id)
    assert [a.name for a in s.scopes()] == ["Household"]
    assert "alex removed the area Garden" in summaries(rig)


@pytest.mark.spec("SCP-002.c")
def test_the_default_area_stays(rig: Rig) -> None:
    s = svc(rig)
    household = s.default_area()
    s.add_scope("alex", "Example BV")
    with pytest.raises(ActionRefused, match="make another area the default first"):
        s.remove_scope("alex", household.id)
    assert s.scope(household.id).name == "Household"


@pytest.mark.spec("SCP-003.a")
def test_editing_the_charter(rig: Rig) -> None:
    s = svc(rig)
    bv = s.add_scope("alex", "Example BV")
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
    bv = s.add_scope("alex", "Example BV")
    s.set_charter("alex", bv.id, "Dutch BV")
    rig.claimed.clock.advance(minutes=5)
    s.set_charter("sam", bv.id, "Dutch BV, quarterly BTW")
    versions = s.charter_versions(bv.id)
    assert [(v.version, v.saved_by, v.text) for v in versions] == [
        (2, "user:sam", "Dutch BV, quarterly BTW"),
        (1, "user:alex", "Dutch BV"),
    ]
    assert versions[0].saved_at > versions[1].saved_at


@pytest.mark.spec("SCP-014.a")
def test_each_area_keeps_its_own_list(rig: Rig) -> None:
    s = svc(rig)
    s.modules.register(Module("alpha", "A test module"))
    s.modules.register(Module("beta", "Another test module"))
    household = s.default_area().id
    s.set_modules("alex", household, ["alpha"])
    garden = s.add_scope("alex", "Garden").id
    assert s.enabled_modules(garden).modules == ()
    s.set_modules("alex", garden, ["beta"])
    assert s.enabled_modules(garden).modules == ("beta",)
    assert s.enabled_modules(household).modules == ("alpha",)
    assert "alex set Garden to enable beta" in summaries(rig)
    with pytest.raises(ActionRefused, match="no module gamma"):
        s.set_modules("alex", garden, ["gamma"])


@pytest.mark.spec("SCP-006.a")
def test_an_item_without_a_scope_is_refused(rig: Rig) -> None:
    s = svc(rig)
    gone = s.add_scope("alex", "Gone")
    s.remove_scope("alex", gone.id)
    with rig.instance.store.session() as session:
        before = session.count_items(gone.id)
    for scope_id in (gone.id, 999, None):
        with pytest.raises(ScopeMissing):
            s.add_item("user:alex", scope_id, "test", "A synthetic item", "test")  # type: ignore[arg-type]
    with rig.instance.store.session() as session:
        assert session.count_items(gone.id) == before == 0
        assert session.get_item(1) is None
