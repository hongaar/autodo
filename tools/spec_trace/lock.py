"""The trace lock: scenario text hashes and covering test source hashes (spec SPT-006)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

LOCK_PATH = Path("openspec") / "trace.lock"

type LockEntry = dict[str, object]  # {"text": str, "tests": {node_id: hash}}
type Lock = dict[str, LockEntry]


def load_lock(root: Path) -> Lock:
    path = root / LOCK_PATH
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return cast(Lock, data.get("scenarios", {}))


def entry_text(entry: LockEntry) -> str:
    return str(entry.get("text", ""))


def entry_tests(entry: LockEntry) -> dict[str, str]:
    tests = entry.get("tests", {})
    return cast(dict[str, str], tests) if isinstance(tests, dict) else {}


def dump_lock(lock: Lock) -> str:
    """Serialise deterministically: sorted keys, 2-space indent, trailing newline."""
    document = {"version": 1, "scenarios": lock}
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def write_lock(root: Path, lock: Lock) -> None:
    (root / LOCK_PATH).write_text(dump_lock(lock), encoding="utf-8")
