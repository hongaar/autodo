"""What modules declare: their tools, keys and the modules themselves, as the service lists them.

AUT-001.a, SBJ-002.a, MIN-010.a/b, SCP-014.b. Synthetic only: the test module ``example``.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.core.assistant.tools import Kind
from autodo.instance import Instance
from autodo.scopes import ActionRefused
from tests.fixtures.instance import claim
from tests.fixtures.synthetic.assistant import EXAMPLE


@pytest.fixture
def instance(tmp_path: Path) -> Iterator[Instance]:
    claimed = claim(tmp_path / "state", modules=(EXAMPLE,))
    assert claimed.instance.assistant  # declares the modules
    yield claimed.instance
    claimed.instance.close()


@pytest.mark.spec("AUT-001.a")
def test_registered_tools_are_listed(instance: Instance) -> None:
    tools = {t.name: t for t in instance.assistant.tools.all()}
    search, tag = tools["example.search"], tools["example.tag"]
    assert search.kind is Kind.READ and search.module == "example"
    assert tag.kind is Kind.ACT and tag.module == "example"
    assert tag.effect is not None and tag.effect.value == "internal"
    assert tag.default_level is not None and tag.default_level.value == "act_with_undo"


@pytest.mark.spec("SBJ-002.a")
def test_keys_are_listed(instance: Instance) -> None:
    keys = {k.name: k for k in instance.assistant.keys.all()}
    expiry, plate = keys["example.expiry"], keys["example.plate"]
    assert expiry.label == "Example expires" and expiry.value_type.value == "date"
    assert expiry.lead_days == 30 and expiry.module == "example"
    assert plate.value_type.value == "text" and plate.identifying and plate.redacted
    assert plate.lead_days is None and plate.module == "example"


@pytest.mark.spec("MIN-010.a")
def test_the_mail_module_is_listed(instance: Instance) -> None:
    modules = {m.name: m for m in instance.scopes.modules.all()}
    assert "mail" in modules and modules["mail"].description


@pytest.mark.spec("MIN-010.b")
def test_the_mailbox_tools_are_listed(instance: Instance) -> None:
    tools = {t.name: t for t in instance.assistant.tools.all()}
    for name, effect in (
        ("mail.mark_read", "external_reversible"),
        ("mail.label", "external_reversible"),
        ("mail.move", "external_reversible"),
        ("mail.create_mailbox", "external_irreversible"),
    ):
        tool = tools[name]
        assert tool.module == "mail" and tool.effect is not None
        assert tool.effect.value == effect, name


@pytest.mark.spec("SCP-014.b")
def test_no_modules_installed(tmp_path: Path) -> None:
    claimed = claim(tmp_path / "bare")
    instance = claimed.instance
    instance.options = dataclasses.replace(instance.options, builtin_modules=False)
    try:
        assert instance.assistant
        scopes = instance.scopes
        assert scopes.modules.all() == []
        household = scopes.default_area().id
        assert scopes.enabled_modules(household).modules == ()
        with pytest.raises(ActionRefused, match="no module mail"):
            scopes.set_modules("alex", household, ["mail"])
    finally:
        instance.close()
