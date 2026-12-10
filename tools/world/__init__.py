"""One synthetic world for the redesign (DEV-006, design D5).

The world is written in ``frontend/src/world/`` and exported to
``tests/fixtures/synthetic/world.json`` by ``npm run world:export``. This tool puts it into a
dev instance:

    python -m tools.world seed --state DIR [--instance NAME]   fill a fresh state folder
    python -m tools.world serve [--port N]   seed a temporary folder, serve the new app

Each screen adds its part of the seed as ``tools/world/parts/<name>.py`` with
``seed(instance, world)``; parts are found by folder and run in name order after ``areas``,
``mail``, ``papers`` and ``money``, which make the things the others link to.
Synthetic only (constitution P2): the seed refuses the default instance ``autodo`` before it
opens anything, and any folder that already holds data.
"""

from __future__ import annotations

import argparse
import importlib
import json
import pkgutil
import sys
import tempfile
from collections.abc import Sequence
from datetime import UTC, date, datetime, time
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from autodo.instance import Instance
    from tests.fixtures.instance import Claimed

WORLD = Path("tests/fixtures/synthetic/world.json")
REAL_INSTANCE = "autodo"
FIRST = ("areas", "mail", "papers", "money")


class Refused(Exception):
    """The seed may not run here. The message says why."""


def load(root: Path = Path()) -> dict[str, Any]:
    return json.loads((root / WORLD).read_text(encoding="utf-8"))


def part_names() -> list[str]:
    package = importlib.import_module("tools.world.parts")

    found = sorted(
        m.name for m in pkgutil.iter_modules(package.__path__) if not m.name.startswith("_")
    )
    return [*[p for p in FIRST if p in found], *[p for p in found if p not in FIRST]]


def check_target(state: Path, instance: str | None) -> None:
    """Refuse the maintainer's real instance and any folder that already holds something."""
    if instance == REAL_INSTANCE:
        raise Refused(
            f"the instance {REAL_INSTANCE} holds real data; use AUTODO_INSTANCE=autodo-test"
        )
    if state.exists() and any(state.iterdir()):
        raise Refused(f"{state} is not empty; the seed only fills a fresh instance")


def fill(instance: Instance, world: dict[str, Any]) -> None:
    for name in part_names():
        importlib.import_module(f"tools.world.parts.{name}").seed(instance, world)


def seeded(state: Path, instance_name: str | None = None) -> Claimed:
    """A claimed instance in ``state`` with the world in it; the user is ``alex``, and its clock
    stands on the world's today."""
    check_target(state, instance_name)
    from tests.fixtures.instance import Clock, claim

    world = load()
    now = datetime.combine(date.fromisoformat(world["today"]), time(9), UTC)
    claimed = claim(state, Clock(now), user=world["user"]["login"])
    fill(claimed.instance, world)
    return claimed


def seed(state: Path, instance_name: str | None = None) -> Instance:
    return seeded(state, instance_name).instance


def serve(port: int) -> None:
    import dataclasses

    from autodo.adapters.web.app import create_web_app
    from autodo.adapters.web.server import build_server
    from tests.fixtures.instance import PASSWORD
    from tests.integration.web.conftest import _site  # pyright: ignore[reportPrivateUsage]

    with tempfile.TemporaryDirectory(prefix="autodo-world-") as tmp:
        claimed = seeded(Path(tmp) / "state")
        instance = claimed.instance
        site = _site(instance, claimed.clock)
        context = dataclasses.replace(site.context(), next_ui=True)
        files = site.tls.files
        app = create_web_app(context)
        server = build_server(app, "127.0.0.1", port, files.server_cert, files.server_key)
        print(
            f"the new app: https://127.0.0.1:{port}/next/  (log in as alex / {PASSWORD}; synthetic)"
        )
        try:
            server.run()
        finally:
            instance.close()


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.world", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    filling = commands.add_parser("seed", help="fill a fresh state folder")
    filling.add_argument("--state", type=Path, required=True)
    filling.add_argument("--instance", default=None, help="the instance's name, e.g. autodo-test")
    serving = commands.add_parser("serve", help="seed a temporary folder and serve the new app")
    serving.add_argument("--port", type=int, default=8766)
    args = parser.parse_args(argv)
    try:
        if args.command == "seed":
            seed(args.state, args.instance).close()
            print(f"seeded {args.state}: log in as alex")
        else:
            serve(args.port)
    except Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    return 0
