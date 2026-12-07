"""Synthetic inputs for the website build (site/website): records, a changelog, launcher stubs.

Digests and checksums are derived from the version at runtime: stable, and obviously fake.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

CHANGELOG = """\
# Changelog

## 1.1.0-rc.2 (2026-12-18)
### New
- You can now pin a todo to the top of Home.

## 1.1.0-rc.1 (2026-12-14)
### Fixed
- Mail from a long thread no longer shows twice.

## 1.0.0 (2026-12-10)
### New
- autodo sorts your mailbox and turns bills into todos.
### Heads-up
- Keep your recovery sheet somewhere safe.
"""


def fake_hex(seed: str) -> str:
    return hashlib.sha256(f"synthetic:{seed}".encode()).hexdigest()


def record(version: str, channel: str, **overrides: object) -> dict[str, object]:
    data: dict[str, object] = {
        "version": version,
        "channel": channel,
        "image": "ghcr.io/hongaar/autodo",
        "digest": f"sha256:{fake_hex(version)}",
        "launcher_sha256": fake_hex(f"launcher-{version}"),
        "published": "2026-12-10",
    }
    data.update(overrides)
    return data


def write_records(directory: Path, *records: dict[str, object]) -> Path:
    """One ``<tag>/release.json`` per record, the layout ``gh release download`` leaves."""
    directory.mkdir(parents=True, exist_ok=True)
    for i, r in enumerate(records):
        folder = directory / f"v{r.get('version', i)}"
        folder.mkdir(exist_ok=True)
        (folder / "release.json").write_text(json.dumps(r), encoding="utf-8")
    return directory


def write_launcher(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "install.sh").write_text("#!/bin/sh\n# synthetic installer stub\necho install\n")
    (directory / "autodo").write_text("#!/bin/sh\n# synthetic launcher stub\necho autodo\n")
    (directory / "install.ps1").write_text("# synthetic Windows installer stub\n'install'\n")
    (directory / "autodo.ps1").write_text("# synthetic Windows launcher stub\n'autodo'\n")
    return directory
