"""No code deletes a filed file's object (P13, ARC-012, documents/archive design D6).

The storage backend can delete, for the health check's own probe object; nothing else calls it
on the local store, and the object store offers no way to delete at all. The cloud mirror's sync
removes older generations, and an object only once the local store no longer holds it (STO-009).
"""

from __future__ import annotations

import ast
from pathlib import Path

from autodo.core.objects import ObjectStore

SRC = Path(__file__).resolve().parents[2] / "backend" / "autodo"
PROBE_ONLY = {"health.py", "cloud.py", "sharing.py"}
"""``cloud.py`` and ``sharing.py`` delete on the cloud mirror only, and never an object the local
store holds; see ``test_cloud_keeps_what_the_store_holds`` and SHR-008.c."""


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


def test_cloud_keeps_what_the_store_holds() -> None:
    """The cloud cleanup never deletes an object the local store still holds (STO-009.a)."""
    from autodo.core.generations import GenerationId, Manifest, cleanup

    kept = GenerationId("1" * 32, 2)
    manifest = Manifest(kept.stem, None, "", "1" * 32, "v", "", "", {}, {})  # type: ignore[arg-type]
    plan = cleanup(
        ["objects/aa/local", "objects/bb/gone"], "1" * 32, manifest, kept, ["objects/aa/local"]
    )
    assert plan.objects == ("objects/bb/gone",)
