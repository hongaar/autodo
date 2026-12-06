"""No code deletes a filed file's object (P13, ARC-012, documents/archive design D6).

The storage backend can delete, for the health check's own probe object; nothing else calls it,
and the object store offers no way to delete at all.
"""

from __future__ import annotations

import ast
from pathlib import Path

from autodo.core.objects import ObjectStore

SRC = Path(__file__).resolve().parents[2] / "src" / "autodo"
PROBE_ONLY = {"health.py"}


def test_the_object_store_cannot_delete() -> None:
    assert not [n for n in dir(ObjectStore) if "delete" in n or "remove" in n]


def test_only_the_health_probe_deletes_from_the_backend() -> None:
    callers: set[str] = set()
    for path in SRC.rglob("*.py"):
        if "adapters/storage" in path.as_posix():
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "delete"
                and "backend" in ast.unparse(node.func.value)
            ):
                callers.add(path.relative_to(SRC).as_posix())
    assert callers == PROBE_ONLY
