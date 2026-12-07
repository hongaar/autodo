"""The image signature check when cosign is installed, and its override (LCH-013, LCH-014)."""

from __future__ import annotations

import re

import pytest

from tests.contract.launcher.conftest import LAUNCHER, PS_LAUNCHER, Host, digest, mutating, ref
from tools.site import ISSUER, SIGNER

# Every test here that takes ``host`` also runs against the PowerShell twin on ``wslc``.
pytestmark = [pytest.mark.spec("LCH-016.a")]

VERIFY_1_0 = [
    "cosign",
    "verify",
    ref("1.0.0"),
    "--certificate-identity",
    "https://github.com/hongaar/autodo/.github/workflows/release.yml@refs/heads/main",
    "--certificate-oidc-issuer",
    "https://token.actions.githubusercontent.com",
]


# ── LCH-013 the check ───────────────────────────────────────────────────────
@pytest.mark.spec("LCH-013.a")
def test_install_verifies_the_digest_before_pulling_it(host: Host) -> None:
    host.runtime("docker").cosign().releases(("1.0.0", "stable"))
    result = host.run("install")
    assert result.returncode == 0, result.stderr
    calls = host.named_calls()
    assert host.cosign_calls() == [VERIFY_1_0]
    assert calls.index(VERIFY_1_0) < calls.index([host.runtime_name, "pull", ref("1.0.0")])
    assert f"Signature verified: {ref('1.0.0')[:-52]}" in result.stdout
    assert "https://localhost:8443/" in result.stdout
    assert host.settings()["version"] == "1.0.0"


@pytest.mark.spec("LCH-013.a")
def test_install_script_passes_through_to_the_check(host: Host) -> None:
    host.runtime("docker").cosign().releases(("1.0.0", "stable"))
    result = host.install_script()
    assert result.returncode == 0, result.stderr
    assert host.cosign_calls() == [VERIFY_1_0]


@pytest.mark.spec("LCH-013.b")
def test_failed_check_stops_install(host: Host) -> None:
    host.runtime("docker").cosign().releases(("1.0.0", "stable"))
    host.set(cosign_fails=[digest("1.0.0")])
    result = host.run("install")
    assert result.returncode != 0
    assert "signature of autodo 1.0.0 did not verify" in result.stderr
    assert "no matching signatures" in result.stderr
    assert "--skip-signature-check" in result.stderr
    assert not (host.settings_path("autodo")).exists()
    assert mutating(host.calls()) == [["verify", *VERIFY_1_0[2:]]]


@pytest.mark.spec("LCH-013.c")
def test_failed_check_stops_upgrade(installed: Host) -> None:
    installed.cosign()
    installed.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    installed.set(cosign_fails=[digest("1.1.0")])
    result = installed.run("upgrade")
    assert result.returncode != 0
    assert "signature of autodo 1.1.0 did not verify" in result.stderr
    assert "autodo 1.0.0 keeps running" in result.stderr
    assert "--skip-signature-check" in result.stderr
    assert [c[:3] for c in installed.cosign_calls()] == [["cosign", "verify", ref("1.1.0")]]
    assert [c for c in mutating(installed.calls()) if c[0] != "verify"] == []
    assert installed.settings()["version"] == "1.0.0"
    assert installed.state()["containers"]["autodo"]["status"] == "running"


@pytest.mark.spec("LCH-013.c")
def test_upgrade_checks_only_the_new_digest(installed: Host) -> None:
    installed.cosign()
    installed.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    result = installed.run("upgrade")
    assert result.returncode == 0, result.stderr
    calls = installed.named_calls()
    verify = [c for c in calls if c[0] == "cosign"]
    assert [c[2] for c in verify] == [ref("1.1.0")]
    assert calls.index(verify[0]) < calls.index([installed.runtime_name, "pull", ref("1.1.0")])


@pytest.mark.spec("LCH-013.d")
def test_no_cosign_no_change(host: Host) -> None:
    host.runtime("docker").releases(("1.0.0", "stable"))
    outputs = [host.run("install")]
    host.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    outputs += [host.run("upgrade", "--check"), host.run("upgrade"), host.run("rollback")]
    for result in outputs:
        assert result.returncode == 0, result.stderr
        assert "signature" not in (result.stdout + result.stderr).lower()
    assert host.runtimes_called() == {host.runtime_name}
    assert host.settings()["version"] == "1.0.0"


@pytest.mark.spec("LCH-013.d")
def test_check_and_rollback_do_not_verify(installed: Host) -> None:
    installed.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    assert installed.run("upgrade").returncode == 0
    installed.cosign()
    installed.forget_calls()
    assert installed.run("upgrade", "--check").returncode == 0
    assert installed.run("rollback").returncode == 0
    assert installed.cosign_calls() == []


@pytest.mark.spec("LCH-013.a")
def test_identity_matches_the_install_page() -> None:
    text = LAUNCHER.read_text()
    assert re.search(rf"^SIGNER={re.escape(SIGNER)}$", text, re.M)
    assert re.search(rf"^ISSUER={re.escape(ISSUER)}$", text, re.M)
    twin = PS_LAUNCHER.read_text()
    assert re.search(rf"^\$Signer = '{re.escape(SIGNER)}'$", twin, re.M)
    assert re.search(rf"^\$Issuer = '{re.escape(ISSUER)}'$", twin, re.M)


# ── LCH-014 the override ────────────────────────────────────────────────────
@pytest.mark.spec("LCH-014.a")
def test_explicit_override(host: Host) -> None:
    host.runtime("docker").cosign().releases(("1.0.0", "stable"))
    host.set(cosign_fails=["sha256:"])
    installed = host.run("install", "--skip-signature-check")
    assert installed.returncode == 0, installed.stderr
    assert "signature check skipped" in installed.stderr
    host.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    upgraded = host.run("upgrade", "--skip-signature-check")
    assert upgraded.returncode == 0, upgraded.stderr
    assert "signature check skipped" in upgraded.stderr
    assert host.cosign_calls() == []
    assert host.settings()["version"] == "1.1.0"
    settings = (host.settings_path("autodo")).read_text()
    assert "skip" not in settings and "signature" not in settings


@pytest.mark.spec("LCH-014.a")
def test_override_is_for_one_command_only(host: Host) -> None:
    host.runtime("docker").cosign().releases(("1.0.0", "stable"))
    assert host.run("install", "--skip-signature-check").returncode == 0
    host.releases(("1.0.0", "stable"), ("1.1.0", "stable"))
    host.set(cosign_fails=[digest("1.1.0")])
    result = host.run("upgrade")
    assert result.returncode != 0
    assert len(host.cosign_calls()) == 1
