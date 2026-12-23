"""Guardrail lint and self-checks (capability platform/repo-guardrails).

Sensitive-looking values (valid IBANs, BSNs, real-world mail domains) are generated at
runtime so this file never trips the lint it tests.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tools.guardrails.lint import (
    ALLOWED_BSNS,
    MAX_FILE_BYTES,
    Violation,
    bsn_is_valid,
    check_file,
    check_paths,
    check_text,
    iban_is_valid,
)
from tools.guardrails.selfcheck import (
    DEVCONTAINER_FILES,
    FORBIDDEN_REFERENCES,
    REQUIRED_DENY_RULES,
    STATE_DENY_RULES,
    check_ci,
    check_devcontainer,
    check_precommit,
    check_settings,
    check_state_privacy,
    dev_stage_lines,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def make_iban(country: str, bban: str) -> str:
    """Build a mod-97-valid IBAN for the given BBAN."""
    numeric = "".join(str(int(ch, 36)) for ch in bban + country + "00")
    check = 98 - int(numeric) % 97
    return f"{country}{check:02d}{bban}"


def make_bsn(prefix: str) -> str:
    """Complete an 8-digit prefix into an 11-proef-valid BSN, or raise if impossible."""
    weighted = sum(int(d) * w for d, w in zip(prefix, range(9, 1, -1), strict=True))
    last = weighted % 11
    if last > 9:
        raise ValueError("no valid check digit")
    return prefix + str(last)


def a_real_looking_bsn() -> str:
    for start in range(23456780, 23456880):
        try:
            candidate = make_bsn(str(start))
        except ValueError:
            continue
        if candidate not in ALLOWED_BSNS:
            return candidate
    raise AssertionError("unreachable")


REAL_BANK_IBAN = make_iban("NL", "INGB" + "0001234567")
FAKE_BANK_IBAN = make_iban("NL", "FAKE" + "0001234567")


def rules(violations: list[Violation]) -> list[str]:
    return [v.rule for v in violations]


# ── GRD-001 IBAN ─────────────────────────────────────────────────────────


@pytest.mark.spec("GRD-001.a")
@pytest.mark.parametrize("spaced", [False, True], ids=["compact", "grouped"])
def test_valid_iban_outside_fixtures_is_rejected(spaced: bool) -> None:
    iban = (
        " ".join(REAL_BANK_IBAN[i : i + 4] for i in range(0, 18, 4)) if spaced else REAL_BANK_IBAN
    )

    violations = check_text("docs/notes.md", f"line one\nPay to {iban} please\n")

    assert rules(violations) == ["iban"]
    assert str(violations[0]).startswith("docs/notes.md:2: iban:")
    assert REAL_BANK_IBAN not in str(violations[0]), "the full IBAN must not be echoed"


@pytest.mark.spec("GRD-001.b")
def test_allowlisted_example_iban_is_accepted() -> None:
    assert check_text("docs/notes.md", "Example: NL91ABNA0417164300\n") == []


@pytest.mark.spec("GRD-001.c")
def test_checksum_invalid_iban_is_ignored() -> None:
    broken = REAL_BANK_IBAN[:-1] + str((int(REAL_BANK_IBAN[-1]) + 1) % 10)
    assert not iban_is_valid(broken)

    assert check_text("docs/notes.md", f"{broken}\n") == []


@pytest.mark.spec("GRD-001.c")
@given(st.text(alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", min_size=10, max_size=10))
def test_generated_ibans_pass_mod97(bban: str) -> None:
    assert iban_is_valid(make_iban("NL", "ABCD" + bban))


@pytest.mark.spec("GRD-001.d")
def test_fixtures_must_use_fictional_bank_code() -> None:
    fixture = "tests/fixtures/synthetic/abn/camt053-basic.xml"

    assert rules(check_text(fixture, f"<IBAN>{REAL_BANK_IBAN}</IBAN>\n")) == ["iban"]
    assert check_text(fixture, f"<IBAN>{FAKE_BANK_IBAN}</IBAN>\n") == []
    assert check_text(fixture, "<IBAN>NL91ABNA0417164300</IBAN>\n") == []


# ── GRD-002 BSN ──────────────────────────────────────────────────────────


@pytest.mark.spec("GRD-002.a")
@pytest.mark.parametrize("keyword", ["BSN:", "burgerservicenummer", "Sofinummer"])
def test_bsn_near_keyword_is_rejected(keyword: str) -> None:
    bsn = a_real_looking_bsn()
    assert bsn_is_valid(bsn)

    assert rules(check_text("docs/x.md", f"{keyword} {bsn}\n")) == ["bsn"]


@pytest.mark.spec("GRD-002.b")
def test_number_without_keyword_is_ignored() -> None:
    bsn = a_real_looking_bsn()
    padding = "x" * 50

    assert check_text("docs/x.md", f"order {bsn}\n") == []
    assert check_text("docs/x.md", f"bsn {padding} {bsn}\n") == []


@pytest.mark.spec("GRD-002.c")
def test_allowlisted_test_bsn_is_accepted() -> None:
    assert bsn_is_valid("111222333")
    assert check_text("docs/x.md", "bsn 111222333\n") == []


# ── GRD-003 email ────────────────────────────────────────────────────────


@pytest.mark.spec("GRD-003.a")
def test_address_at_public_provider_is_rejected() -> None:
    address = "someone" + "@" + "gm" + "ail.com"

    violations = check_text("docs/x.md", f"contact {address}\n")

    assert rules(violations) == ["email"]


@pytest.mark.spec("GRD-003.b")
def test_reserved_and_noreply_addresses_are_accepted() -> None:
    text = (
        "jan@example.com a@shop.test noreply@anthropic.com "
        "12345+bot@users.noreply.github.com x@host.invalid pkg@1.2.3 `@pytest.mark.spec`\n"
    )

    assert check_text("docs/x.md", text) == []


# ── GRD-004 data files ───────────────────────────────────────────────────


@pytest.mark.spec("GRD-004.a")
def test_blocked_extension_outside_fixtures_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "statements").mkdir()
    (tmp_path / "statements" / "jan.csv").write_text("date,amount\n")

    assert rules(check_file(tmp_path, "statements/jan.csv")) == ["data-file"]


@pytest.mark.spec("GRD-004.b")
def test_blocked_extension_inside_fixtures_is_accepted(tmp_path: Path) -> None:
    rel = "tests/fixtures/synthetic/abn/camt053-basic.xml"
    (tmp_path / rel).parent.mkdir(parents=True)
    (tmp_path / rel).write_text(f"<Document><IBAN>{FAKE_BANK_IBAN}</IBAN></Document>\n")

    assert check_file(tmp_path, rel) == []


@pytest.mark.spec("GRD-004.d")
def test_android_app_xml_is_accepted(tmp_path: Path) -> None:
    strings = "android/app/src/main/res/values/strings.xml"
    export = "android/app/src/main/res/raw/export.csv"
    for rel in (strings, export):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("<resources />\n")

    assert check_file(tmp_path, strings) == []
    assert rules(check_file(tmp_path, export)) == ["data-file"]


@pytest.mark.spec("GRD-004.c")
def test_oversized_file_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "big.md").write_text("a" * (MAX_FILE_BYTES + 1))

    violations = check_file(tmp_path, "big.md")

    assert rules(violations) == ["file-size"]
    assert str(MAX_FILE_BYTES + 1) in str(violations[0])


# ── GRD-006 agent deny rules ─────────────────────────────────────────────


@pytest.mark.spec("GRD-006.a")
def test_missing_deny_rule_fails_selfcheck(tmp_path: Path) -> None:
    settings = json.loads((REPO_ROOT / ".claude" / "settings.json").read_text())
    removed = REQUIRED_DENY_RULES[0]
    settings["permissions"]["deny"].remove(removed)
    broken = tmp_path / "settings.json"
    broken.write_text(json.dumps(settings))

    problems = check_settings(broken)

    assert len(problems) == 1
    assert removed in problems[0]


@pytest.mark.spec("GRD-006.b")
def test_repository_settings_pass() -> None:
    assert check_settings(REPO_ROOT / ".claude" / "settings.json") == []


# ── GRD-013 the stable instance is off limits ─────────────────────────────

SETTINGS = REPO_ROOT / ".claude" / "settings.json"
LAUNCHER_E2E = REPO_ROOT / "scripts" / "launcher-e2e"


def _matches(rule: str, subject: str) -> bool:
    """A model of Claude Code's deny matching, to show what a rule reaches: ``*`` in a shell rule
    matches anything; in a path rule ``*`` stays within one segment and ``**`` crosses them."""
    tool, _, pattern = rule.partition("(")
    pattern = pattern.removesuffix(")")
    if tool in ("Bash", "PowerShell"):
        regex = ".*".join(re.escape(part) for part in pattern.split("*"))
    else:
        pattern = "/" + pattern.removeprefix("//") if pattern.startswith("//") else pattern
        regex = "".join(
            ".*" if part == "**" else "[^/]*" if part == "*" else re.escape(part)
            for part in re.split(r"(\*\*|\*)", pattern)
        )
    return re.fullmatch(regex, subject) is not None


STABLE_INSTANCE = [
    ("Read", "/var/lib/docker/volumes/autodo-state/_data/instance.json"),
    ("Read", "/var/lib/docker/volumes/autodo-state-pre-1.0.0-rc.1/_data/autodo.db"),
    ("Edit", "~/.local/share/containers/storage/volumes/autodo-state/_data/autodo.db"),
    ("Read", "/mnt/wsl/docker-desktop-data/data/docker/volumes/autodo-state/_data/x"),
    ("Bash", "docker exec autodo sh"),
    ("Bash", "docker exec -it autodo autodo healthcheck"),
    ("Bash", "podman cp autodo:/state ./copy"),
    ("Bash", "docker volume inspect autodo-state"),
    ("Bash", "docker run --rm -v autodo-state:/data alpine ls /data"),
    ("Bash", "autodo uninstall --purge"),
    ("Bash", "autodo upgrade"),
]
NOT_STABLE = [
    ("Read", "/var/lib/docker/volumes/autodo-test-state/_data/instance.json"),
    ("Read", "/var/lib/docker/volumes/autodo-dev-state/_data/instance.json"),
    ("Bash", "docker exec autodo-dev-app uv run pytest"),
    ("Bash", "docker volume rm autodo-e2e-123-state"),
    ("Bash", "docker run --rm -v autodo-test-state:/data alpine true"),
    ("Bash", "AUTODO_INSTANCE=autodo-test autodo install"),
    ("Bash", "uv run autodo run"),
    ("Bash", "autodo --version"),
]
WINDOWS_STABLE = [
    ("Read", "/mnt/c/Users/alex/AppData/Roaming/autodo/autodo.env"),
    ("Edit", "/mnt/c/Users/alex/AppData/Local/wslc/sessions/default/storage.vhdx"),
    ("Read", "/c/Users/alex/AppData/Local/wslc/sessions/default/storage.vhdx"),
    ("Bash", "wslc exec autodo sh"),
    ("Bash", "wslc.exe exec -it autodo sh"),
    ("Bash", "wslc container exec autodo sh"),
    ("Bash", "wslc cp autodo:/state ./copy"),
    ("Bash", "wslc.exe volume rm autodo-state-pre-1.0.0"),
    ("Bash", "wslc run --rm -v autodo-state:/data alpine ls /data"),
    ("Bash", 'cmd.exe /c "wslc exec autodo sh"'),
    ("Bash", "powershell.exe -Command wslc volume inspect autodo-state"),
    ("Bash", "/mnt/c/Windows/System32/wslc.exe exec autodo sh"),
    ("Bash", "autodo.cmd status"),
    ("Bash", "/mnt/c/Users/alex/AppData/Local/autodo/bin/autodo.cmd uninstall --purge"),
    ("Bash", 'cmd.exe /c "autodo stop"'),
    ("Bash", "powershell.exe -File 'C:\\Users\\alex\\autodo.ps1' logs"),
    ("PowerShell", "wslc exec autodo sh"),
    ("PowerShell", "autodo upgrade"),
]
WINDOWS_NOT_STABLE = [
    ("Read", "/mnt/c/Users/alex/Code/autodo/README.md"),
    ("Bash", "wslc exec autodo-test sh"),
    ("Bash", "wslc.exe exec -it autodo-dev-app sh"),
    ("Bash", "wslc cp autodo-e2e-123:/tmp/x ./x"),
    ("Bash", "wslc volume rm autodo-test-state"),
    ("Bash", "wslc run --rm -v autodo-dev-state:/data alpine true"),
    ("Bash", 'cmd.exe /c "wslc volume rm autodo-e2e-123-state"'),
    ("Bash", "powershell.exe -File scripts/launcher-e2e.ps1"),
    ("Bash", "grep -n wslc.exe launcher/autodo.ps1"),
    ("PowerShell", "wslc exec autodo-test sh"),
    ("PowerShell", "Get-Content launcher/autodo.ps1"),
]


@pytest.mark.spec("GRD-013.a")
@pytest.mark.parametrize(
    "rule", ["Read(//var/lib/docker/volumes/autodo-state*/**)", "Bash(docker exec autodo *)"]
)
def test_missing_state_volume_rule_fails_selfcheck(tmp_path: Path, rule: str) -> None:
    settings = json.loads(SETTINGS.read_text())
    settings["permissions"]["deny"].remove(rule)
    broken = tmp_path / "settings.json"
    broken.write_text(json.dumps(settings))

    problems = check_state_privacy(broken, LAUNCHER_E2E)

    assert len(problems) == 1 and rule in problems[0]


@pytest.mark.spec("GRD-013.b")
def test_repository_settings_keep_agents_off_the_stable_instance() -> None:
    assert check_state_privacy(SETTINGS, LAUNCHER_E2E) == []
    deny = json.loads(SETTINGS.read_text())["permissions"]["deny"]
    assert set(STATE_DENY_RULES) <= set(deny)


@pytest.mark.spec("GRD-013.b")
@pytest.mark.parametrize(("tool", "subject"), STABLE_INSTANCE)
def test_the_rules_reach_the_stable_instance(tool: str, subject: str) -> None:
    rules = [r for r in STATE_DENY_RULES if r.startswith(f"{tool}(")]
    assert any(_matches(rule, subject) for rule in rules), subject


@pytest.mark.spec("GRD-013.b")
@pytest.mark.parametrize(("tool", "subject"), NOT_STABLE)
def test_the_rules_leave_dev_and_throwaway_instances_alone(tool: str, subject: str) -> None:
    rules = [r for r in STATE_DENY_RULES if r.startswith(f"{tool}(")]
    assert not [rule for rule in rules if _matches(rule, subject)], subject


@pytest.mark.spec("GRD-014.a")
@pytest.mark.parametrize(
    "rule",
    [
        "Read(//mnt/c/Users/*/AppData/Local/wslc/**)",
        "Bash(wslc* exec autodo *)",
        "Bash(cmd.exe *autodo status*)",
        "PowerShell(wslc* exec autodo *)",
    ],
)
def test_missing_windows_rule_fails_selfcheck(tmp_path: Path, rule: str) -> None:
    test_missing_state_volume_rule_fails_selfcheck(tmp_path, rule)


@pytest.mark.spec("GRD-014.b")
@pytest.mark.parametrize(("tool", "subject"), WINDOWS_STABLE)
def test_the_rules_reach_the_stable_instance_on_windows(tool: str, subject: str) -> None:
    test_the_rules_reach_the_stable_instance(tool, subject)


@pytest.mark.spec("GRD-014.b")
@pytest.mark.parametrize(("tool", "subject"), WINDOWS_NOT_STABLE)
def test_the_windows_rules_leave_other_instances_alone(tool: str, subject: str) -> None:
    test_the_rules_leave_dev_and_throwaway_instances_alone(tool, subject)


@pytest.mark.spec("GRD-013.c")
def test_the_launcher_e2e_test_uses_a_throwaway_instance(tmp_path: Path) -> None:
    script = tmp_path / "launcher-e2e"
    text = LAUNCHER_E2E.read_text().replace('INSTANCE="autodo-e2e-$$"', 'INSTANCE="autodo"')
    script.write_text(text)

    problems = check_state_privacy(SETTINGS, script)

    assert any("throwaway instance" in p for p in problems)


# ── GRD-008 pre-commit hooks ─────────────────────────────────────────────


@pytest.mark.spec("GRD-008.a")
@pytest.mark.parametrize(
    "hook_id", ["betterleaks", "guardrails", "openspec-validate", "spec-trace-static"]
)
def test_missing_hook_fails_selfcheck(tmp_path: Path, hook_id: str) -> None:
    original = (REPO_ROOT / ".pre-commit-config.yaml").read_text()
    assert check_precommit(REPO_ROOT / ".pre-commit-config.yaml") == []
    broken = tmp_path / ".pre-commit-config.yaml"
    broken.write_text(original.replace(f"id: {hook_id}\n", "id: something-else\n"))

    problems = check_precommit(broken)

    assert problems
    assert hook_id in problems[0]


# ── GRD-009 CI workflow ──────────────────────────────────────────────────

GOOD_WORKFLOW = """\
name: ci
on:
  push:
  pull_request:
permissions:
  contents: read
jobs:
  gate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@{sha}  # v5
      - run: scripts/dev build
      - run: scripts/dev gate
""".replace("{sha}", "a" * 40)


@pytest.mark.spec("GRD-009.a")
def test_workflow_runs_gate_on_push_and_pr(tmp_path: Path) -> None:
    workflow = tmp_path / "ci.yml"
    workflow.write_text(GOOD_WORKFLOW)
    assert check_ci(workflow) == []
    assert check_ci(REPO_ROOT / ".github" / "workflows" / "ci.yml") == []

    workflow.write_text(GOOD_WORKFLOW.replace("  pull_request:\n", ""))
    assert any("pull_request" in p for p in check_ci(workflow))

    workflow.write_text(GOOD_WORKFLOW.replace("scripts/dev gate", "echo hi"))
    assert any("gate command" in p for p in check_ci(workflow))


@pytest.mark.spec("GRD-009.b")
@pytest.mark.parametrize(
    ("needle", "replacement", "expected"),
    [
        ("echo hi", "echo ${{ secrets.TOKEN }}", "secrets"),
        ("actions/checkout@" + "a" * 40, "actions/checkout@v5", "not pinned"),
        ("actions/checkout@" + "a" * 40, "actions/checkout@main", "not pinned"),
    ],
)
def test_secrets_and_unpinned_actions_fail(
    tmp_path: Path, needle: str, replacement: str, expected: str
) -> None:
    text = GOOD_WORKFLOW.replace(
        "- run: scripts/dev gate",
        "- run: echo hi\n      - run: scripts/dev gate",
    )
    workflow = tmp_path / "ci.yml"
    workflow.write_text(text.replace(needle, replacement))

    problems = check_ci(workflow)

    assert any(expected in p for p in problems), problems
    assert any(":" in p.split("ci.yml", 1)[1] for p in problems), "must name the offending line"


@pytest.mark.spec("GRD-009.c")
@pytest.mark.parametrize(
    "step",
    ["uv run python -m tools.gate", "python -m tools.gate --fast", "cd x && scripts/dev gate"],
)
def test_gate_outside_dev_container_fails(tmp_path: Path, step: str) -> None:
    workflow = tmp_path / "ci.yml"
    workflow.write_text(GOOD_WORKFLOW.replace("scripts/dev gate", step))

    problems = check_ci(workflow)

    assert any("dev container" in p for p in problems), problems

    wrapped = "scripts/dev run uv run python -m tools.gate"
    workflow.write_text(GOOD_WORKFLOW.replace("scripts/dev gate", wrapped))
    assert check_ci(workflow) == []


# ── GRD-010 dev container mounts the repository only ─────────────────────


@pytest.fixture
def dev_root(tmp_path: Path) -> Path:
    """A copy of the repository's dev container definitions."""
    for rel in DEVCONTAINER_FILES:
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO_ROOT / rel, target)
    return tmp_path


def _devcontainer(root: Path) -> dict[str, object]:
    from tools.guardrails.selfcheck import load_jsonc

    return load_jsonc((root / ".devcontainer" / "devcontainer.json").read_text())


def _write_devcontainer(root: Path, config: dict[str, object]) -> None:
    (root / ".devcontainer" / "devcontainer.json").write_text(json.dumps(config, indent=2))


@pytest.mark.spec("GRD-010.a")
@pytest.mark.parametrize(
    ("key", "value", "expected"),
    [
        ("mounts", ["source=/home,target=/home,type=bind"], "mounts"),
        ("runArgs", ["--init", "-v", "/home:/home"], "-v"),
        ("runArgs", ["--volume=/home:/home"], "--volume"),
        ("runArgs", ["--mount", "type=bind,source=/home,target=/home"], "--mount"),
        ("workspaceMount", "source=/home,target=/workspace,type=bind", "workspaceMount"),
    ],
)
def test_extra_mount_in_devcontainer_fails(
    dev_root: Path, key: str, value: object, expected: str
) -> None:
    config = _devcontainer(dev_root)
    config[key] = value
    _write_devcontainer(dev_root, config)

    problems = check_devcontainer(dev_root)

    assert any("devcontainer.json" in p and expected in p for p in problems), problems


@pytest.mark.spec("GRD-010.b")
@pytest.mark.parametrize(
    "extra",
    [
        '  -v "$HOME:/host" \\',
        '  --volume "$HOME:/host" \\',
        "  --mount type=bind,source=/srv,target=/srv \\",
    ],
)
def test_second_mount_in_wrapper_fails(dev_root: Path, extra: str) -> None:
    wrapper = dev_root / "scripts" / "dev"
    lines = wrapper.read_text().splitlines()
    index = next(i for i, line in enumerate(lines) if ":/workspace" in line and "REPO_ROOT" in line)
    lines.insert(index + 1, extra)
    wrapper.write_text("\n".join(lines) + "\n")

    problems = check_devcontainer(dev_root)

    assert any(f"scripts/dev:{index + 2}" in p for p in problems), problems


@pytest.mark.spec("GRD-010.b")
def test_single_foreign_mount_in_wrapper_fails(dev_root: Path) -> None:
    wrapper = dev_root / "scripts" / "dev"
    text = wrapper.read_text()
    assert '"$REPO_ROOT:/workspace"' in text
    wrapper.write_text(text.replace('"$REPO_ROOT:/workspace"', '"$HOME:/workspace"'))

    problems = check_devcontainer(dev_root)

    assert any("scripts/dev:" in p and "repository" in p for p in problems), problems


@pytest.mark.spec("GRD-010.c")
@pytest.mark.parametrize("rel", ["Containerfile", ".devcontainer/devcontainer.json", "scripts/dev"])
@pytest.mark.parametrize("reference", FORBIDDEN_REFERENCES)
def test_forbidden_reference_fails(dev_root: Path, rel: str, reference: str) -> None:
    path = dev_root / rel
    if rel.endswith(".json"):
        config = _devcontainer(dev_root)
        config["containerEnv"] = {"X": f"/somewhere/{reference}/x"}
        _write_devcontainer(dev_root, config)
    elif rel == "Containerfile":
        text = path.read_text()
        marker = "\nFROM base AS dev\n"
        assert marker in text
        path.write_text(text.replace(marker, marker + f"# see /somewhere/{reference}/x\n"))
    else:
        path.write_text(path.read_text() + f"# see /somewhere/{reference}/x\n")

    problems = check_devcontainer(dev_root)

    assert any(rel in p and reference in p and f"{rel}:" in p for p in problems), problems


DEV_LINEAGE = """\
ARG GLOBAL=1
FROM docker.io/library/python@sha256:{digest} AS base
ENV A=1
FROM docker.io/library/node@sha256:{digest} AS node
FROM base AS dev
COPY --from=node /usr/local/bin/node /usr/local/bin/node
RUN true
FROM base AS runtime
ENV AUTODO_DATA_DIR=/state
"""


@pytest.mark.spec("GRD-010.e")
def test_runtime_stage_may_name_the_data_dir(dev_root: Path) -> None:
    text = DEV_LINEAGE.format(digest="ab" * 32)
    (dev_root / "Containerfile").write_text(text)

    assert check_devcontainer(dev_root) == []
    assert dev_stage_lines(text) == {1, 2, 3, 4, 5, 6, 7}


@pytest.mark.spec("GRD-010.e")
@pytest.mark.parametrize(
    ("after", "stage"),
    [("RUN true\n", "dev"), ("ENV A=1\n", "base it builds on"), (" AS node\n", "copied")],
)
def test_data_dir_in_dev_lineage_still_fails(dev_root: Path, after: str, stage: str) -> None:
    text = DEV_LINEAGE.format(digest="ab" * 32)
    assert after in text, stage
    text = text.replace(after, after + "ENV AUTODO_DATA_DIR=/state\n", 1)
    (dev_root / "Containerfile").write_text(text)

    problems = check_devcontainer(dev_root)

    assert len(problems) == 1, problems
    assert "Containerfile:" in problems[0]
    assert "AUTODO_DATA_DIR" in problems[0]


def test_containerfile_without_dev_stage_is_scanned_whole() -> None:
    text = "FROM a AS one\nRUN x\nFROM b AS two\nRUN y\n"
    assert dev_stage_lines(text) == {1, 2, 3, 4}


@pytest.mark.spec("GRD-010.d")
def test_repository_dev_container_passes() -> None:
    assert check_devcontainer(REPO_ROOT) == []


@pytest.mark.spec("GRD-010.d")
@pytest.mark.parametrize("rel", ["Containerfile", ".devcontainer/devcontainer.json", "scripts/dev"])
def test_missing_definition_is_reported(dev_root: Path, rel: str) -> None:
    (dev_root / rel).unlink()

    problems = check_devcontainer(dev_root)

    assert any(rel in p and "missing" in p for p in problems), problems


def test_lint_runs_clean_on_repository() -> None:
    """Not a spec scenario: guards against the repo itself regressing."""
    if shutil.which("git") is None:
        pytest.skip("git not available")
    assert [str(v) for v in check_paths(REPO_ROOT)] == []


SPEC = """# Example

## Requirements

### Requirement: ABC-002 Example requirement
The example SHALL work.

#### Scenario: ABC-002.a First case
- **WHEN** it runs
- **THEN** it SHALL work
"""


def spec_repo(tmp_path: Path, code: str) -> Path:
    (tmp_path / "openspec" / "specs" / "example").mkdir(parents=True)
    (tmp_path / "openspec" / "specs" / "example" / "spec.md").write_text(SPEC)
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "thing.py").write_text(code)
    return tmp_path


def test_citing_a_living_id_is_accepted(tmp_path: Path) -> None:
    root = spec_repo(
        tmp_path, '"""It works (ABC-002, ABC-002.a); AES-256 and XYZ-001 are not IDs."""\n'
    )

    assert check_paths(root, ["src/thing.py"]) == []


def test_citing_an_id_no_spec_has_is_rejected(tmp_path: Path) -> None:
    unused = "-".join(("SEC", "001"))  # built here, so the repository itself stays clean
    root = spec_repo(
        tmp_path, f"# ABC-001 is gone, ABC-002.z never was, {unused} is not used again\n"
    )

    violations = check_paths(root, ["src/thing.py"])

    assert rules(violations) == ["spec-id", "spec-id", "spec-id"]
    assert [str(v).split(": ")[-1].split()[0] for v in violations] == [
        "ABC-001",
        "ABC-002.z",
        unused,
    ]


def test_an_active_change_makes_its_ids_citable(tmp_path: Path) -> None:
    root = spec_repo(tmp_path, "# ABC-003.a comes with the change\n")
    delta = root / "openspec" / "changes" / "more" / "specs" / "example"
    delta.mkdir(parents=True)
    added = SPEC.replace("## Requirements", "## ADDED Requirements").replace("ABC-002", "ABC-003")
    (delta / "spec.md").write_text(added)

    assert check_paths(root, ["src/thing.py"]) == []


def test_release_notes_may_cite_old_ids(tmp_path: Path) -> None:
    root = spec_repo(tmp_path, "")
    (root / "CHANGELOG.md").write_text("- ABC-001 was removed\n")

    assert check_paths(root, ["CHANGELOG.md"]) == []
