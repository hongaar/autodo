"""The synthetic world as a dev seed (DEV-006). Synthetic only."""

from __future__ import annotations

from pathlib import Path

import pytest

from autodo.instance import Instance
from tests.fixtures.instance import PASSWORD, Clock, options
from tools import world


@pytest.mark.spec("DEV-006.a")
def test_seeding_a_throwaway_instance(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    state = tmp_path / "autodo-test"
    assert world.main(["seed", "--state", str(state), "--instance", "autodo-test"]) == 0
    instance = Instance(state, Clock(), options())
    try:
        instance.login("alex", PASSWORD)
        assert [u.name for u in instance.users()] == ["alex"]
        areas = {a.name: a.stock for a in instance.scopes.areas()}
        assert areas == {"Household": "mint", "Business": "sky"}
    finally:
        instance.close()
    before = sorted(p.relative_to(state) for p in state.rglob("*"))
    assert world.main(["seed", "--state", str(state), "--instance", "autodo-test"]) == 2
    assert "is not empty" in capsys.readouterr().err
    assert sorted(p.relative_to(state) for p in state.rglob("*")) == before


@pytest.mark.spec("DEV-006.b")
def test_the_real_instance_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[object] = []
    monkeypatch.setattr("tests.fixtures.instance.claim", lambda *a, **k: opened.append(a))  # pyright: ignore[reportUnknownLambdaType]
    state = tmp_path / "state"
    assert world.main(["seed", "--state", str(state), "--instance", "autodo"]) == 2
    assert opened == [] and not state.exists()


def test_the_world_is_synthetic() -> None:
    found = world.load(Path(__file__).resolve().parents[2])
    assert found["user"]["email"].endswith("@example.com")
    assert all(a["stock"] in ("mint", "sky", "butter", "lilac") for a in found["areas"])
