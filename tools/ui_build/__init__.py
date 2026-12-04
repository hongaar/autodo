"""Build the web UI's assets: the stylesheet and the icon sprite (change `friendly-ui`, design D2).

``uv run python -m tools.ui_build`` writes ``static/app.css`` and ``static/icons.svg``.
``--check`` builds them into a temporary folder and fails when the committed files differ, so a
template change without a rebuild is caught by the gate (like a lock file).

The stylesheet is built by the Tailwind CSS CLI pinned in ``package.json``. Its input imports
``tailwindcss`` from ``node_modules``; the dev container keeps the packages in ``/opt/node``, so a
missing ``node_modules`` is linked there first.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

WEB = Path("src/autodo/adapters/web")
STYLES = WEB / "styles"
STATIC = WEB / "static"
CSS_IN = STYLES / "app.css"
ICONS = STYLES / "icons"
OUTPUTS = ("app.css", "icons.svg")
CONTAINER_MODULES = Path("/opt/node/node_modules")

_SVG = re.compile(r"<svg[^>]*>(?P<body>.*)</svg>", re.S)
_TAG = re.compile(r"\s*/>")


def ensure_node_modules(root: Path) -> None:
    here = root / "node_modules"
    if not here.exists() and CONTAINER_MODULES.is_dir():
        here.symlink_to(CONTAINER_MODULES)


def sprite(icons: Path) -> str:
    """One ``<symbol>`` per Lucide icon, keeping only its shapes (no comments, sizes or classes)."""
    symbols: list[str] = []
    for path in sorted(icons.glob("*.svg")):
        found = _SVG.search(path.read_text(encoding="utf-8"))
        if found is None:
            raise SystemExit(f"{path}: no <svg> element")
        shapes = " ".join(line.strip() for line in found["body"].splitlines() if line.strip())
        shapes = _TAG.sub("/>", shapes)
        symbols.append(f'<symbol id="{path.stem}" viewBox="0 0 24 24">{shapes}</symbol>')
    return (
        '<svg xmlns="http://www.w3.org/2000/svg">\n'
        "<!-- Lucide icons (ISC licence), see third-party-licences.txt -->\n"
        + "\n".join(symbols)
        + "\n</svg>\n"
    )


def build(root: Path, out: Path) -> None:
    ensure_node_modules(root)
    cli = ["npx", "--no-install", "@tailwindcss/cli"]
    argv = [*cli, "-i", str(root / CSS_IN), "-o", str(out / "app.css"), "--minify"]
    done = subprocess.run(argv, cwd=root, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        sys.stderr.write(done.stdout + done.stderr)
        raise SystemExit("the Tailwind CSS build failed")
    css = (out / "app.css").read_text(encoding="utf-8")
    (out / "app.css").write_text(css.rstrip("\n") + "\n", encoding="utf-8")
    (out / "icons.svg").write_text(sprite(root / ICONS), encoding="utf-8")


def check(root: Path) -> int:
    with tempfile.TemporaryDirectory() as tmp:
        build(root, Path(tmp))
        stale = [
            name
            for name in OUTPUTS
            if (Path(tmp) / name).read_bytes() != (root / STATIC / name).read_bytes()
        ]
    if stale:
        print(f"out of date: {', '.join(stale)}; run `uv run python -m tools.ui_build`")
        return 1
    print("the web UI assets are up to date")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    root = Path.cwd()
    if args == ["--check"]:
        return check(root)
    if args:
        print("usage: python -m tools.ui_build [--check]")
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        build(root, Path(tmp))
        for name in OUTPUTS:
            shutil.copyfile(Path(tmp) / name, root / STATIC / name)
    print(f"wrote {', '.join(str(STATIC / n) for n in OUTPUTS)}")
    return 0
