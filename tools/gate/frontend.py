"""The frontend gate: Biome, tsc, Vitest with a JUnit report, and the build (``npm run gate``).

In the dev container the frontend's packages are baked into the image, outside the mounted
repository; when the checkout has no ``frontend/node_modules``, it is linked to them.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

MODULES_ENV = "AUTODO_FRONTEND_MODULES"


def link_modules(frontend: Path) -> None:
    modules = frontend / "node_modules"
    baked = os.environ.get(MODULES_ENV)
    if baked and not modules.exists() and Path(baked).is_dir():
        modules.symlink_to(baked, target_is_directory=True)


def main() -> int:
    frontend = Path.cwd() / "frontend"
    link_modules(frontend)
    return subprocess.run(["npm", "--prefix", str(frontend), "run", "gate"], check=False).returncode


if __name__ == "__main__":
    sys.exit(main())
