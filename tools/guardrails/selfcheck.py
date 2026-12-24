"""Self-checks: agent deny rules, pre-commit hooks, CI workflow, dev container and the dev
compose stack, third-party notices, the history scan and the release workflow (GRD-006, GRD-008 to
GRD-012, DEV-001, REL-005)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, cast

import yaml

DENY_TOOLS = ("Read", "Edit", "Write")
DENY_PATHS = ("~/autodo-data/**", "~/.password-store/**", "~/.gnupg/**")
REQUIRED_DENY_RULES = tuple(f"{tool}({path})" for path in DENY_PATHS for tool in DENY_TOOLS)

# GRD-013: the stable instance's state (ADR 0013 §6). `autodo-state*` is the launcher's
# default volume and its pre-upgrade copies; throwaway instances (`autodo-test-state`) and
# the dev stack (`autodo-dev-*`) don't match.
STATE_VOLUME_PATHS = (
    "//var/lib/docker/volumes/autodo-state*/**",  # Docker Engine, rootful
    "~/.local/share/docker/volumes/autodo-state*/**",  # Docker, rootless
    "~/.local/share/containers/storage/volumes/autodo-state*/**",  # Podman, rootless
    "//var/lib/containers/storage/volumes/autodo-state*/**",  # Podman, rootful
    "//mnt/wsl/docker-desktop-data/data/docker/volumes/autodo-state*/**",  # Docker Desktop (older)
    "//mnt/wsl/docker-desktop/**/volumes/autodo-state*/**",  # Docker Desktop (newer)
)
# GRD-014: the stable install on Windows, as WSL (`/mnt/c`) and Claude Code on Windows (`/c`)
# spell it.
WINDOWS_PATHS = tuple(
    f"//{drive}/Users/*/AppData/{folder}/**"
    for drive in ("mnt/c", "c")
    for folder in ("Roaming/autodo", "Local/wslc")  # launcher settings; wslc's volumes
)
LAUNCHER_COMMANDS = (
    "install", "status", "logs", "start", "stop", "open", "upgrade", "rollback", "uninstall",
    "self-update",
)  # fmt: skip
# How a command line in a WSL distro starts a Windows program.
WINDOWS_SHELLS = ("cmd.exe *", "powershell.exe *", "pwsh.exe *", "/mnt/c/*")


def _container_rules(tool: str, runtime: str) -> tuple[str, ...]:
    return (
        f"{tool}({runtime} exec autodo *)",
        f"{tool}({runtime} exec * autodo *)",
        f"{tool}({runtime} cp autodo:/*)",
        f"{tool}({runtime} cp * autodo:/*)",
        f"{tool}({runtime} volume * autodo-state*)",
        f"{tool}({runtime} run *autodo-state*)",
    )


STATE_DENY_RULES = (
    *(f"{tool}({path})" for path in STATE_VOLUME_PATHS for tool in DENY_TOOLS),
    *(f"{tool}({path})" for path in WINDOWS_PATHS for tool in DENY_TOOLS),
    "Edit(~/.config/autodo/**)",
    "Write(~/.config/autodo/**)",
    *(rule for runtime in ("docker", "podman") for rule in _container_rules("Bash", runtime)),
    *(f"Bash(autodo {command}*)" for command in LAUNCHER_COMMANDS),
    # `wslc*` is also `wslc.exe`, and `wslc container exec`.
    *(
        rule
        for shell in ("", *WINDOWS_SHELLS)
        for rule in _container_rules("Bash", f"{shell}wslc*")
    ),
    "Bash(autodo.cmd *)",
    *(
        rule
        for shell in WINDOWS_SHELLS
        for rule in (
            f"Bash({shell}autodo.cmd*)",
            f"Bash({shell}autodo.ps1*)",
            *(f"Bash({shell}autodo {command}*)" for command in LAUNCHER_COMMANDS),
        )
    ),
    # Claude Code on Windows has a PowerShell tool with rules of its own.
    *_container_rules("PowerShell", "wslc*"),
    "PowerShell(autodo.cmd *)",
    *(f"PowerShell(autodo {command}*)" for command in LAUNCHER_COMMANDS),
)
_E2E_INSTANCE = re.compile(r'^INSTANCE="?(?P<name>[^"\s]*)', re.MULTILINE)

# hook id -> text its entry must contain (None: any entry, e.g. a remote hook)
REQUIRED_HOOKS: dict[str, str | None] = {
    "betterleaks": None,
    "guardrails": "tools.guardrails check",
    "openspec-validate": "openspec validate --all --strict",
    "spec-trace-static": "tools.spec_trace --static",
}

GATE_COMMAND = "tools.gate"
DEV_WRAPPER = "scripts/dev"
_USES = re.compile(r"^\s*-?\s*uses:\s*['\"]?(?P<ref>[^'\"\s#]+)")
_SHA = re.compile(r"^[0-9a-f]{40}$")


def check_settings(path: Path) -> list[str]:
    try:
        settings = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"{path}: cannot read settings: {exc}"]
    deny = set(cast(list[str], settings.get("permissions", {}).get("deny", [])))
    return [f"{path}: missing deny rule {rule}" for rule in REQUIRED_DENY_RULES if rule not in deny]


def check_state_privacy(settings_path: Path, launcher_e2e: Path) -> list[str]:
    """GRD-013, GRD-014: agents are kept off the stable instance; launcher tests use a throwaway."""
    try:
        settings = json.loads(settings_path.read_text(encoding="utf-8"))
        script = launcher_e2e.read_text(encoding="utf-8")
    except (OSError, json.JSONDecodeError) as exc:
        return [f"cannot read {settings_path} or {launcher_e2e}: {exc}"]
    deny = set(cast(list[str], settings.get("permissions", {}).get("deny", [])))
    problems = [
        f"{settings_path}: missing deny rule {rule} (the stable instance's state)"
        for rule in STATE_DENY_RULES
        if rule not in deny
    ]
    match = _E2E_INSTANCE.search(script)
    if match is None or match["name"] in ("", "autodo"):
        problems.append(
            f"{launcher_e2e}: INSTANCE must default to a throwaway instance name, never autodo"
        )
    return problems


def check_precommit(path: Path) -> list[str]:
    try:
        config = cast(dict[str, Any], yaml.safe_load(path.read_text(encoding="utf-8")) or {})
    except (OSError, yaml.YAMLError) as exc:
        return [f"{path}: cannot read pre-commit config: {exc}"]
    hooks: dict[str, str] = {}
    for repo in cast(list[dict[str, Any]], config.get("repos", [])):
        for hook in cast(list[dict[str, Any]], repo.get("hooks", [])):
            hooks[str(hook.get("id"))] = str(hook.get("entry", ""))
    problems: list[str] = []
    for hook_id, needle in REQUIRED_HOOKS.items():
        if hook_id not in hooks:
            problems.append(f"{path}: missing pre-commit hook {hook_id}")
        elif needle is not None and needle not in hooks[hook_id]:
            problems.append(f"{path}: hook {hook_id} must run '{needle}'")
    return problems


def check_ci(path: Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8")
        workflow = cast(dict[Any, Any], yaml.safe_load(text) or {})
    except (OSError, yaml.YAMLError) as exc:
        return [f"{path}: cannot read workflow: {exc}"]
    problems: list[str] = []

    trigger_names = _triggers(workflow)
    for required in ("push", "pull_request"):
        if required not in trigger_names:
            problems.append(f"{path}: workflow does not trigger on {required}")

    runs_gate = False
    for job in cast(dict[str, Any], workflow.get("jobs", {}) or {}).values():
        for step in cast(list[dict[str, Any]], cast(dict[str, Any], job).get("steps", []) or []):
            command = str(step.get("run", "")).strip()
            if not _is_gate_step(command):
                continue
            runs_gate = True
            if not command.startswith(f"{DEV_WRAPPER} "):
                problems.append(
                    f"{path}: gate step '{command}' does not run in the dev container "
                    f"(run it through {DEV_WRAPPER})"
                )
    if not runs_gate:
        problems.append(f"{path}: no step runs the gate command ({GATE_COMMAND})")

    for lineno, line in enumerate(text.splitlines(), start=1):
        if "secrets." in line.split("#", 1)[0]:
            problems.append(f"{path}:{lineno}: workflow references repository secrets")
        if match := _USES.match(line):
            ref = match["ref"]
            if ref.startswith(("./", "docker://")):
                continue
            _, _, version = ref.partition("@")
            if not _SHA.match(version):
                problems.append(f"{path}:{lineno}: action {ref} is not pinned to a commit SHA")
    return problems


def _is_gate_step(command: str) -> bool:
    return GATE_COMMAND in command or f"{DEV_WRAPPER} gate" in command


def _triggers(workflow: dict[Any, Any]) -> set[str]:
    # PyYAML (YAML 1.1) parses the bare key `on` as boolean True.
    triggers = workflow.get("on", workflow.get(True, {}))
    if isinstance(triggers, str):
        return {triggers}
    if isinstance(triggers, list):
        return {str(t) for t in cast(list[Any], triggers)}
    return {str(t) for t in cast(dict[Any, Any], triggers or {})}


def check_workflow_triggers(workflows: Path) -> list[str]:
    """GRD-009.d: no workflow runs on pull_request_target (it gets a write token on fork PRs)."""
    problems: list[str] = []
    for path in sorted([*workflows.glob("*.yml"), *workflows.glob("*.yaml")]):
        try:
            workflow = cast(dict[Any, Any], yaml.safe_load(path.read_text(encoding="utf-8")) or {})
        except (OSError, yaml.YAMLError) as exc:
            problems.append(f"{path}: cannot read workflow: {exc}")
            continue
        if "pull_request_target" in _triggers(workflow):
            problems.append(f"{path}: workflow triggers on pull_request_target")
    return problems


# ── GRD-012 history secret scan ────────────────────────────────────────────

HISTORY_SCAN = "betterleaks git"
SCAN_CONFIG = ".betterleaks.toml"
_CONFIG_ARG = re.compile(r"(?:--config|-c)(?:=|\s+)['\"]?(?P<path>[^'\"\s]+)")


def _precommit_hook(path: Path, hook_id: str) -> tuple[dict[str, Any], dict[str, Any]] | None:
    config = cast(dict[str, Any], yaml.safe_load(path.read_text(encoding="utf-8")) or {})
    for repo in cast(list[dict[str, Any]], config.get("repos", [])):
        for hook in cast(list[dict[str, Any]], repo.get("hooks", [])):
            if hook.get("id") == hook_id:
                return repo, hook
    return None


def _uses_config(command: str) -> bool:
    return any(m["path"].removeprefix("./") == SCAN_CONFIG for m in _CONFIG_ARG.finditer(command))


def check_history_scan(ci: Path, precommit: Path) -> list[str]:
    try:
        workflow = cast(dict[Any, Any], yaml.safe_load(ci.read_text(encoding="utf-8")) or {})
        found = _precommit_hook(precommit, "betterleaks")
    except (OSError, yaml.YAMLError) as exc:
        return [f"{ci}: cannot read workflow: {exc}"]
    problems: list[str] = []
    pinned: str | None = None
    if found is not None:
        repo, hook = found
        pinned = str(repo.get("rev", "")).removeprefix("v") or None
        args = " ".join(str(a) for a in cast(list[Any], hook.get("args") or []))
        if not _uses_config(args):
            problems.append(
                f"{precommit}: the betterleaks hook runs without --config {SCAN_CONFIG}"
            )
    for name, job in cast(dict[str, Any], workflow.get("jobs", {}) or {}).items():
        steps = cast(list[dict[str, Any]], cast(dict[str, Any], job).get("steps", []) or [])
        scans = [str(s.get("run", "")) for s in steps if HISTORY_SCAN in str(s.get("run", ""))]
        if not scans:
            continue
        checkouts = [s for s in steps if str(s.get("uses", "")).startswith("actions/checkout@")]
        if not checkouts or any(
            cast(dict[str, Any], s.get("with") or {}).get("fetch-depth") != 0 for s in checkouts
        ):
            problems.append(f"{ci}: job {name} scans a shallow checkout (set fetch-depth: 0)")
        env = {
            str(k): str(v)
            for k, v in cast(dict[Any, Any], cast(dict[str, Any], job).get("env") or {}).items()
        }
        if env.get("BETTERLEAKS_VERSION") != pinned:
            problems.append(
                f"{ci}: job {name} runs betterleaks {env.get('BETTERLEAKS_VERSION')},"
                f" pre-commit pins {pinned}"
            )
        for run in scans:
            line = next(ln for ln in run.splitlines() if HISTORY_SCAN in ln)
            if not _uses_config(line):
                problems.append(
                    f"{ci}: job {name} runs '{HISTORY_SCAN}' without --config {SCAN_CONFIG}"
                )
        return problems
    return [*problems, f"{ci}: no job runs '{HISTORY_SCAN}' over the full history"]


# ── GRD-010 dev container ──────────────────────────────────────────────────

DEVCONTAINER_JSON = ".devcontainer/devcontainer.json"
DEVCONTAINER_FILES = ("Containerfile", DEVCONTAINER_JSON, DEV_WRAPPER)
FORBIDDEN_REFERENCES = (
    "autodo-data",
    "anjofito-data",
    "AUTODO_DATA_DIR",
    "ANJOFITO_DATA_DIR",
    ".password-store",
    ".gnupg",
    "docker.sock",
    "podman.sock",
    "SSH_AUTH_SOCK",
)
MOUNT_FLAGS = ("-v", "--volume", "--mount")
WORKSPACE_SOURCE = "source=${localWorkspaceFolder}"
_MOUNT_FLAG = re.compile(r"(?:^|\s)(-v|--volume|--mount)(?:[\s=]|$)")
_JSONC_COMMENT = re.compile(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/', re.DOTALL)


def load_jsonc(text: str) -> dict[str, Any]:
    """Parse JSON with comments (devcontainer files allow ``//`` and ``/* */``)."""
    stripped = _JSONC_COMMENT.sub(lambda m: m[0] if m[0].startswith('"') else "", text)
    return cast(dict[str, Any], json.loads(stripped))


DEV_STAGE = "dev"
_FROM = re.compile(r"^\s*FROM\s+(\S+)(?:\s+AS\s+(\S+))?", re.IGNORECASE)
_COPY_FROM = re.compile(r"--from=(\S+)")


def dev_stage_lines(text: str) -> set[int]:
    """Line numbers of the Containerfile parts the dev image is built from (GRD-010.e).

    That is the lines before the first ``FROM`` (global ``ARG``s), the ``dev`` stage, and every
    stage it builds on or copies from, transitively. Other stages (``runtime``) don't count.
    """
    lines = text.splitlines()
    stages: dict[str, tuple[int, int, str]] = {}  # name -> (first line, last line, base)
    order: list[tuple[str, int, str]] = []
    for number, line in enumerate(lines, start=1):
        match = _FROM.match(line)
        if match:
            order.append((match.group(2) or f"#{len(order)}", number, match.group(1)))
    first_from = order[0][1] if order else len(lines) + 1
    for index, (name, start, base) in enumerate(order):
        end = order[index + 1][1] - 1 if index + 1 < len(order) else len(lines)
        stages[name] = (start, end, base)
    wanted: set[str] = set()
    pending = [DEV_STAGE] if DEV_STAGE in stages else [name for name, _, _ in order]
    while pending:
        name = pending.pop()
        if name in wanted or name not in stages:
            continue
        wanted.add(name)
        start, end, base = stages[name]
        pending.append(base)
        pending.extend(_COPY_FROM.findall("\n".join(lines[start - 1 : end])))
    numbers = set(range(1, first_from))
    for name in wanted:
        start, end, _ = stages[name]
        numbers.update(range(start, end + 1))
    return numbers


def _forbidden(rel: str, text: str) -> list[str]:
    counted = dev_stage_lines(text) if rel == "Containerfile" else None
    return [
        f"{rel}:{lineno}: refers to {reference}, which the dev container must never see"
        for lineno, line in enumerate(text.splitlines(), start=1)
        for reference in FORBIDDEN_REFERENCES
        if reference in line and (counted is None or lineno in counted)
    ]


def _check_devcontainer_json(rel: str, text: str) -> list[str]:
    try:
        config = load_jsonc(text)
    except json.JSONDecodeError as exc:
        return [f"{rel}: cannot parse: {exc}"]
    problems: list[str] = []
    if config.get("mounts"):
        problems.append(f"{rel}: declares mounts; only the workspace may be mounted")
    for arg in cast(list[Any], config.get("runArgs", []) or []):
        flag = str(arg).split("=", 1)[0]
        if flag in MOUNT_FLAGS:
            problems.append(f"{rel}: runArgs passes {flag}; only the workspace may be mounted")
    workspace_mount = config.get("workspaceMount")
    if workspace_mount is not None and WORKSPACE_SOURCE not in str(workspace_mount):
        problems.append(f"{rel}: workspaceMount must have {WORKSPACE_SOURCE} as its source")
    return problems


def _check_wrapper(rel: str, text: str) -> list[str]:
    mounts: list[tuple[int, str]] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        code = line.split("#", 1)[0]
        if _MOUNT_FLAG.search(code):
            mounts.append((lineno, code))
    if not mounts:
        return [f"{rel}: mounts nothing; it must mount the repository at /workspace"]
    problems = [
        f"{rel}:{lineno}: extra mount; the repository must be the only mount"
        for lineno, _ in mounts[1:]
    ]
    lineno, code = mounts[0]
    if "REPO_ROOT" not in code or ":/workspace" not in code:
        problems.append(
            f"{rel}:{lineno}: the mount must bind the repository ($REPO_ROOT:/workspace)"
        )
    return problems


def check_devcontainer(root: Path) -> list[str]:
    problems: list[str] = []
    for rel in DEVCONTAINER_FILES:
        path = root / rel
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            problems.append(f"{rel}: missing dev container definition")
            continue
        problems.extend(_forbidden(rel, text))
        if rel == DEVCONTAINER_JSON:
            problems.extend(_check_devcontainer_json(rel, text))
        elif rel == DEV_WRAPPER:
            problems.extend(_check_wrapper(rel, text))
    return problems


# ── DEV-001 dev compose stack ───────────────────────────────────────────────

DEV_COMPOSE = "compose.dev.yaml"
DEV_PROJECT = "autodo-dev"
DEV_PORT = "127.0.0.1:8444:8443"
DEV_SERVICE = "app"
COMPOSE_FORBIDDEN = (
    "autodo-data",
    "anjofito-data",
    ".password-store",
    ".gnupg",
    "docker.sock",
    "podman.sock",
    "SSH_AUTH_SOCK",
)


def _compose_forbidden(rel: str, text: str) -> list[str]:
    return [
        f"{rel}:{lineno}: refers to {reference}, which the dev stack must never see"
        for lineno, line in enumerate(text.splitlines(), start=1)
        for reference in COMPOSE_FORBIDDEN
        if reference in line.split("#", 1)[0]
    ]


def _volume_parts(entry: object) -> tuple[str, str, str]:
    """``(source, target, mode)`` of a short or long compose volume entry."""
    if isinstance(entry, dict):
        spec = cast(dict[str, Any], entry)
        mode = "ro" if spec.get("read_only") else "rw"
        return str(spec.get("source", "")), str(spec.get("target", "")), mode
    parts = str(entry).split(":")
    mode = parts[2] if len(parts) > 2 else "rw"
    return parts[0], parts[1] if len(parts) > 1 else "", mode


def _is_host_path(source: str) -> bool:
    return source.startswith((".", "/", "~", "$"))


def check_dev_compose(root: Path) -> list[str]:
    """DEV-001.a, DEV-001.b: the dev stack runs the runtime image on the source only."""
    rel = DEV_COMPOSE
    try:
        text = (root / rel).read_text(encoding="utf-8")
    except FileNotFoundError:
        return [f"{rel}: missing dev compose stack"]
    problems = _compose_forbidden(rel, text)
    try:
        config = cast(dict[str, Any], yaml.safe_load(text) or {})
    except yaml.YAMLError as exc:
        return [*problems, f"{rel}: cannot parse: {exc}"]
    services = cast(dict[str, Any], config.get("services") or {})
    service = cast(dict[str, Any] | None, services.get(DEV_SERVICE))
    if service is None:
        return [*problems, f"{rel}: has no `{DEV_SERVICE}` service"]
    build = service.get("build")
    target = cast(dict[str, Any], build).get("target") if isinstance(build, dict) else None
    if target != "runtime":
        problems.append(f"{rel}: the {DEV_SERVICE} service must build the `runtime` target")
    host_mounts: list[tuple[str, str, str]] = []
    state_volume = False
    for entry in cast(list[object], service.get("volumes") or []):
        source, dest, mode = _volume_parts(entry)
        if _is_host_path(source):
            host_mounts.append((source, dest, mode))
        elif dest == "/state":
            state_volume = True
            if not source.startswith(DEV_PROJECT):
                problems.append(f"{rel}: the /state volume must be named {DEV_PROJECT}-*")
    sources = [s for s, _, _ in host_mounts]
    if len(host_mounts) != 1 or not sources[0].rstrip("/").startswith("./backend"):
        problems.append(f"{rel}: the only host path mounted must be ./backend (found {sources})")
    for source, _, mode in host_mounts:
        if "ro" not in mode.split(","):
            problems.append(f"{rel}: the mount of {source} must be read-only (:ro)")
    if not state_volume:
        problems.append(f"{rel}: /state must be a named volume")
    raw_environment: object = service.get("environment") or {}
    environment: dict[str, object]
    if isinstance(raw_environment, list):
        pairs = (str(e).split("=", 1) for e in cast(list[object], raw_environment))
        environment = {p[0]: p[1] if len(p) > 1 else "" for p in pairs}
    else:
        environment = cast(dict[str, object], raw_environment)
    if str(environment.get("AUTODO_DEV_RELOAD")) != "1":
        problems.append(f"{rel}: the {DEV_SERVICE} service must set AUTODO_DEV_RELOAD=1")
    ports = [str(port) for port in cast(list[object], service.get("ports") or [])]
    for port in ports:
        if not port.startswith("127.0.0.1:"):
            problems.append(f"{rel}: port {port} must be published on 127.0.0.1 only")
    if ports != [DEV_PORT]:
        problems.append(
            f"{rel}: the {DEV_SERVICE} service must publish exactly {DEV_PORT} "
            f"(the launcher's instance uses 8443), found {ports}"
        )
    if config.get("name") != DEV_PROJECT:
        problems.append(f"{rel}: the project must be named `{DEV_PROJECT}`")
    return problems


# ── REL-005 release workflow ────────────────────────────────────────────────

RELEASE_JOBS = ("detect", "gate", "build", "sign", "publish")
# permission -> the jobs that may hold it with write access (REL-005.b)
WRITE_ALLOWED = {
    "packages": {"build", "sign", "publish"},
    "id-token": {"sign", "site"},
    "pages": {"site"},
    "contents": {"publish"},
}
VERSION_BUILD_ARG = "AUTODO_VERSION=${{ needs.detect.outputs.version }}"


def _job_steps(job: dict[str, Any]) -> list[dict[str, Any]]:
    return cast(list[dict[str, Any]], job.get("steps", []) or [])


def _step_text(step: dict[str, Any]) -> str:
    return json.dumps(step, sort_keys=False)


def _first(steps: list[dict[str, Any]], needle: str) -> int | None:
    return next((i for i, step in enumerate(steps) if needle in _step_text(step)), None)


def _needs(job: dict[str, Any]) -> set[str]:
    needs = job.get("needs", [])
    return {needs} if isinstance(needs, str) else {str(n) for n in cast(list[Any], needs or [])}


def _ancestors(jobs: dict[str, dict[str, Any]], name: str) -> set[str]:
    seen: set[str] = set()
    todo = list(_needs(jobs.get(name, {})))
    while todo:
        parent = todo.pop()
        if parent not in seen:
            seen.add(parent)
            todo.extend(_needs(jobs.get(parent, {})))
    return seen


def _permission_problems(path: Path, workflow: dict[Any, Any]) -> list[str]:
    problems: list[str] = []
    top = workflow.get("permissions")
    if top != {"contents": "read"}:
        problems.append(
            f"{path}: top-level permissions must be exactly 'contents: read', not {top!r}"
        )
    jobs = cast(dict[str, dict[str, Any]], workflow.get("jobs", {}) or {})
    for name, job in jobs.items():
        granted: object = job.get("permissions", {}) or {}
        if isinstance(granted, str):
            problems.append(
                f"{path}: job {name} sets permissions to {granted!r}; list them per scope"
            )
            continue
        for scope, level in cast(dict[str, str], granted).items():
            allowed = WRITE_ALLOWED.get(scope)
            if level == "write" and allowed is not None and name not in allowed:
                problems.append(f"{path}: job {name} may not get '{scope}: write'")
    return problems


def check_release_workflow(path: Path) -> list[str]:
    """REL-005.a/b/d, REL-001.c: the release workflow's shape, order and permissions."""
    try:
        text = path.read_text(encoding="utf-8")
        workflow = cast(dict[Any, Any], yaml.safe_load(text) or {})
    except (OSError, yaml.YAMLError) as exc:
        return [f"{path}: cannot read workflow: {exc}"]
    problems: list[str] = []

    triggers = workflow.get("on", workflow.get(True, {}))
    if _triggers(workflow) != {"push", "workflow_dispatch"}:
        problems.append(f"{path}: must trigger on push to main and workflow_dispatch only")
    elif cast(dict[str, Any], (cast(dict[str, Any], triggers).get("push") or {})).get(
        "branches"
    ) != ["main"]:
        problems.append(f"{path}: push must be limited to the main branch")

    for lineno, line in enumerate(text.splitlines(), start=1):
        if "secrets." in line.split("#", 1)[0]:
            problems.append(f"{path}:{lineno}: workflow references repository secrets")
        match = _USES.match(line)
        if (
            match
            and not match["ref"].startswith(("./", "docker://"))
            and not _SHA.match(match["ref"].partition("@")[2])
        ):
            problems.append(f"{path}:{lineno}: action {match['ref']} is not pinned to a commit SHA")
    problems += _permission_problems(path, workflow)

    jobs = cast(dict[str, dict[str, Any]], workflow.get("jobs", {}) or {})
    missing = [name for name in RELEASE_JOBS if name not in jobs]
    if missing:
        return [*problems, f"{path}: missing jobs {', '.join(missing)}"]

    # The detect job stops the run for 0.0.0 or an existing tag; everything else waits for it.
    detect = _step_text({"steps": _job_steps(jobs["detect"])})
    if "0.0.0" not in detect or "refs/tags/v" not in detect:
        problems.append(f"{path}: job detect must stop on version 0.0.0 and on an existing tag")
    for name, job in jobs.items():
        if name == "detect":
            continue
        if "detect" not in _ancestors(jobs, name):
            problems.append(f"{path}: job {name} does not wait for detect")
        if _needs(job) == {"detect"} and "needs.detect.outputs.release" not in str(
            job.get("if", "")
        ):
            problems.append(f"{path}: job {name} must run only when detect says to release")

    order = {"build": "gate", "sign": "build", "publish": "sign"}
    for name, before in order.items():
        if before not in _ancestors(jobs, name):
            problems.append(f"{path}: job {name} must come after {before}")

    gate_steps = _job_steps(jobs["gate"])
    if _first(gate_steps, f"{DEV_WRAPPER} gate") is None:
        problems.append(f"{path}: job gate must run '{DEV_WRAPPER} gate'")

    build = _job_steps(jobs["build"])
    pushed = _first(build, "push=true")
    for needle in ("scripts/smoke", "scripts/upgrade-test"):
        at = _first(build, needle)
        if at is None:
            problems.append(f"{path}: job build must run {needle}")
        elif pushed is not None and at > pushed:
            problems.append(f"{path}: job build must run {needle} before the push")
    if pushed is None:
        problems.append(f"{path}: job build must push the image by digest")
    image_builds = [s for s in build if "build-push-action" in str(s.get("uses", ""))]
    if not image_builds or any(VERSION_BUILD_ARG not in _step_text(s) for s in image_builds):
        problems.append(f"{path}: every image build must pass {VERSION_BUILD_ARG} (REL-001.c)")

    sign = _step_text({"steps": _job_steps(jobs["sign"])})
    if "needs.build.outputs.digest" not in _step_text(jobs["sign"]) or "cosign sign" not in sign:
        problems.append(f"{path}: job sign must cosign the digest pushed by build")
    for needle in ("cosign attest", "attest-build-provenance"):
        if needle not in sign:
            problems.append(f"{path}: job sign must run {needle}")

    publish = _job_steps(jobs["publish"])
    tagged = _first(publish, "git push origin")
    released = _first(publish, "gh release create")
    if released is None or released != len(publish) - 1:
        problems.append(f"{path}: the GitHub Release must be the last step of job publish")
    if tagged is None or (released is not None and tagged > released):
        problems.append(f"{path}: job publish must push the tag before the GitHub Release")
    if released is not None and "release.json" not in _step_text(publish[released]):
        problems.append(f"{path}: the GitHub Release must upload release.json (REL-005.d)")
    if _first(publish, "tools.release release-json") is None:
        problems.append(f"{path}: job publish must write release.json with tools.release")
    return problems


# ── REL-014 release pull request workflow ───────────────────────────────────

RELEASE_PR_WRITES = {"contents", "pull-requests", "actions"}
SYNC_PRS = "tools.release sync-prs"
CHECK_BRANCH = "tools.release check-branch"


def check_release_pr_workflow(path: Path, ci: Path) -> list[str]:
    """REL-014.a/b, REL-016.d: release-pr.yml's triggers, permissions and the one command that
    pushes; ci.yml can be started by it and checks the release branches."""
    try:
        text = path.read_text(encoding="utf-8")
        workflow = cast(dict[Any, Any], yaml.safe_load(text) or {})
        ci_workflow = cast(dict[Any, Any], yaml.safe_load(ci.read_text(encoding="utf-8")) or {})
    except (OSError, yaml.YAMLError) as exc:
        return [f"{path}: cannot read workflow: {exc}"]
    problems: list[str] = []

    triggers = cast(dict[str, Any], workflow.get("on", workflow.get(True, {})) or {})
    if _triggers(workflow) != {"push", "workflow_dispatch"}:
        problems.append(f"{path}: must trigger on push to main and workflow_dispatch only")
    elif cast(dict[str, Any], triggers.get("push") or {}).get("branches") != ["main"]:
        problems.append(f"{path}: push must be limited to the main branch")

    if workflow.get("permissions") != {"contents": "read"}:
        problems.append(f"{path}: top-level permissions must be exactly 'contents: read'")
    jobs = cast(dict[str, dict[str, Any]], workflow.get("jobs", {}) or {})
    for name, job in jobs.items():
        granted = cast(dict[str, str], job.get("permissions", {}) or {})
        for scope, level in granted.items():
            if level == "write" and scope not in RELEASE_PR_WRITES:
                problems.append(f"{path}: job {name} may not get '{scope}: write'")

    runs = [
        str(step.get("run", ""))
        for job in jobs.values()
        for step in cast(list[dict[str, Any]], job.get("steps", []) or [])
    ]
    if not any(SYNC_PRS in command for command in runs):
        problems.append(f"{path}: no step runs '{SYNC_PRS}'")
    if any("git push" in command for command in runs):
        problems.append(f"{path}: only '{SYNC_PRS}' may push (to release/next and release/promote)")

    for lineno, line in enumerate(text.splitlines(), start=1):
        if "secrets." in line.split("#", 1)[0]:
            problems.append(f"{path}:{lineno}: workflow references repository secrets")
        match = _USES.match(line)
        ref = match["ref"] if match else ""
        local = ref.startswith(("./", "docker://"))
        if ref and not local and not _SHA.match(ref.partition("@")[2]):
            problems.append(f"{path}:{lineno}: action {ref} is not pinned to a commit SHA")

    if "workflow_dispatch" not in _triggers(ci_workflow):
        problems.append(f"{ci}: must accept workflow_dispatch, so release-pr.yml can start it")
    problems.extend(_check_release_branch_step(ci, ci_workflow))
    return problems


def _check_release_branch_step(ci: Path, workflow: dict[Any, Any]) -> list[str]:
    """REL-016.d: the required gate job checks release branches, in pull requests (head_ref) and in
    the manual runs release-pr.yml starts (ref_name)."""
    jobs = cast(dict[str, dict[str, Any]], workflow.get("jobs", {}) or {})
    steps = cast(list[dict[str, Any]], (jobs.get("gate") or {}).get("steps", []) or [])
    for step in steps:
        if CHECK_BRANCH not in str(step.get("run", "")):
            continue
        condition = str(step.get("if", ""))
        if "'release/'" in condition and all(r in condition for r in ("head_ref", "ref_name")):
            return []
        return [f"{ci}: the '{CHECK_BRANCH}' step must run on branches under release/ only"]
    return [f"{ci}: the gate job must run '{CHECK_BRANCH}' on release branches"]


# ── REL-023 the Android app to Google Play ──────────────────────────────────

PLAY_UPLOAD_ACTION = "upload-google-play@"


def check_android_play_workflow(path: Path) -> list[str]:
    """REL-023.d: android-play.yml's triggers, permissions, secrets and its one track."""
    try:
        text = path.read_text(encoding="utf-8")
        workflow = cast(dict[Any, Any], yaml.safe_load(text) or {})
    except (OSError, yaml.YAMLError) as exc:
        return [f"{path}: cannot read workflow: {exc}"]
    problems: list[str] = []

    triggers = cast(dict[str, Any], workflow.get("on", workflow.get(True, {})) or {})
    after = cast(dict[str, Any], triggers.get("workflow_run") or {})
    if _triggers(workflow) != {"workflow_run", "workflow_dispatch"}:
        problems.append(f"{path}: must trigger on workflow_run and workflow_dispatch only")
    elif (after.get("workflows"), after.get("types"), after.get("branches")) != (
        ["release"],
        ["completed"],
        ["main"],
    ):
        problems.append(f"{path}: must run when the release workflow completed on main")

    if workflow.get("permissions") != {"contents": "read"}:
        problems.append(f"{path}: top-level permissions must be exactly 'contents: read'")
    jobs = cast(dict[str, dict[str, Any]], workflow.get("jobs", {}) or {})
    for name, job in jobs.items():
        granted: object = job.get("permissions", {}) or {}
        if isinstance(granted, str):
            problems.append(f"{path}: job {name} must list its permissions per scope")
            continue
        for scope, level in cast(dict[str, str], granted).items():
            if level == "write" and (name, scope) != ("upload", "id-token"):
                problems.append(f"{path}: job {name} may not get '{scope}: write'")

    upload = jobs.get("upload", {})
    if "secrets" in _step_text(upload):
        problems.append(f"{path}: job upload may not reference secrets")
    tracks = [
        cast(dict[str, Any], step.get("with") or {})
        for job in jobs.values()
        for step in _job_steps(job)
        if PLAY_UPLOAD_ACTION in str(step.get("uses", ""))
    ]
    if not tracks or any(t.get("tracks") != "internal" or "track" in t for t in tracks):
        problems.append(f"{path}: the app may be uploaded to the internal track only")

    for lineno, line in enumerate(text.splitlines(), start=1):
        match = _USES.match(line)
        ref = match["ref"] if match else ""
        if ref and not ref.startswith("./") and not _SHA.match(ref.partition("@")[2]):
            problems.append(f"{path}:{lineno}: action {ref} is not pinned to a commit SHA")
    return problems


def check_notices(root: Path) -> list[str]:
    """GRD-011: THIRD_PARTY_NOTICES matches the lock files and the bundled list."""
    from tools.notices import check

    return check(root)


def selfcheck(root: Path) -> list[str]:
    return [
        *check_settings(root / ".claude" / "settings.json"),
        *check_state_privacy(root / ".claude" / "settings.json", root / "scripts" / "launcher-e2e"),
        *check_precommit(root / ".pre-commit-config.yaml"),
        *check_ci(root / ".github" / "workflows" / "ci.yml"),
        *check_workflow_triggers(root / ".github" / "workflows"),
        *check_release_workflow(root / ".github" / "workflows" / "release.yml"),
        *check_release_pr_workflow(
            root / ".github" / "workflows" / "release-pr.yml",
            root / ".github" / "workflows" / "ci.yml",
        ),
        *check_android_play_workflow(root / ".github" / "workflows" / "android-play.yml"),
        *check_history_scan(
            root / ".github" / "workflows" / "ci.yml", root / ".pre-commit-config.yaml"
        ),
        *check_notices(root),
        *check_devcontainer(root),
        *check_dev_compose(root),
    ]
