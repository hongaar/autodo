"""Layer boundary import contract (platform/repo-guardrails GRD-007)."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


def _lint_imports(cwd: Path, *, pythonpath: Path) -> subprocess.CompletedProcess[str]:
    exe = shutil.which("lint-imports")
    assert exe is not None, "lint-imports must be installed (uv sync)"
    env = {"PATH": str(Path(sys.executable).parent), "PYTHONPATH": str(pythonpath)}
    return subprocess.run([exe], cwd=cwd, env=env, capture_output=True, text=True, check=False)


@pytest.mark.spec("GRD-007.a")
def test_forbidden_import_breaks_contract(tmp_path: Path) -> None:
    pkg = tmp_path / "src" / "sample"
    for sub in ("core", "ports", "adapters"):
        (pkg / sub).mkdir(parents=True)
        (pkg / sub / "__init__.py").write_text("")
    (pkg / "__init__.py").write_text("")
    (pkg / "adapters" / "bank.py").write_text("VALUE = 1\n")
    (pkg / "core" / "ledger.py").write_text("from sample.adapters.bank import VALUE\n")
    (tmp_path / ".importlinter").write_text(
        "[importlinter]\n"
        "root_packages =\n    sample\n\n"
        "[importlinter:contract:layers]\n"
        "name = core and ports do not import adapters\n"
        "type = forbidden\n"
        "source_modules =\n    sample.core\n    sample.ports\n"
        "forbidden_modules =\n    sample.adapters\n"
    )

    result = _lint_imports(tmp_path, pythonpath=tmp_path / "src")

    assert result.returncode != 0
    assert "sample.core.ledger" in result.stdout
    assert "sample.adapters.bank" in result.stdout


@pytest.mark.spec("GRD-007.b")
def test_repository_honours_contract() -> None:
    result = _lint_imports(REPO_ROOT, pythonpath=REPO_ROOT / "backend")

    assert result.returncode == 0, result.stdout + result.stderr
