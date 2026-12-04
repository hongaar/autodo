"""Shared fixtures for integration tests: a claimed, unlocked instance in ``tmp_path``."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.fixtures.instance import Claimed, claim


@pytest.fixture
def claimed(tmp_path: Path) -> Iterator[Claimed]:
    result = claim(tmp_path / "state")
    yield result
    result.instance.close()
