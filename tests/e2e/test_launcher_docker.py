"""The launcher against a real container runtime (platform/launcher, design D11; slow).

Runs ``scripts/launcher-e2e`` on the runtime image named by ``AUTODO_LAUNCHER_E2E_IMAGE`` (CI runs
the script directly on the image it just built, in the ``image-smoke`` job). Skipped without a
working runtime or an image. The script only uses a throwaway instance, ``autodo-e2e-<pid>``.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "launcher-e2e"


def _runtime() -> str | None:
    runtime = os.environ.get("AUTODO_CONTAINER_RUNTIME", "docker")
    if shutil.which(runtime) is None:
        return None
    done = subprocess.run([runtime, "info"], capture_output=True, check=False, timeout=30)
    return runtime if done.returncode == 0 else None


@pytest.mark.spec("LCH-003.a", "LCH-006.a", "LCH-006.b", "LCH-007.a", "LCH-008.b")
def test_launcher_against_a_real_runtime() -> None:
    image = os.environ.get("AUTODO_LAUNCHER_E2E_IMAGE")
    if not image or _runtime() is None:
        pytest.skip("needs a container runtime and AUTODO_LAUNCHER_E2E_IMAGE")
    result = subprocess.run(
        [str(SCRIPT), image], capture_output=True, text=True, timeout=900, check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "launcher-e2e: OK" in result.stdout


@pytest.mark.spec("LCH-002.a")
def test_the_e2e_script_never_uses_a_real_instance_name() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    assert re.search(r'^INSTANCE="autodo-e2e-\$\$"$', text, re.M)
    assert 'AUTODO_INSTANCE="$INSTANCE"' in text
    assert "AUTODO_INSTANCE=autodo " not in text
