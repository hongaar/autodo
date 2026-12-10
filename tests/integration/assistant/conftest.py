"""An unlocked instance with fake models and the synthetic ``example`` module."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.fixtures.llm import Rig, make_rig
from tests.fixtures.synthetic.assistant import EXAMPLE, REMOVED, STUCK


@pytest.fixture
def rig(tmp_path: Path) -> Iterator[Rig]:
    made = make_rig(tmp_path / "state", modules=(EXAMPLE,))
    yield made
    REMOVED.clear()
    STUCK.clear()
    made.instance.close()
