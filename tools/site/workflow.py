"""The contract for ``.github/workflows/site.yml`` (WWW-009): a list of problems, empty if met."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, cast

import yaml

TRIGGERS = {"workflow_dispatch", "workflow_call", "push"}
PUSH_BRANCHES = ["main"]
PUSH_PATHS = {"site/**", "tools/site/**", ".github/workflows/site.yml"}
PERMISSIONS = {"contents": "read", "pages": "write", "id-token": "write"}
UPLOAD = "actions/upload-pages-artifact@"
CHECKOUT = "actions/checkout@"
DEPLOY = "actions/deploy-pages@"
_PINNED = re.compile(r"^[\w.-]+/[\w.-]+(?:/[\w./-]+)?@[0-9a-f]{40}$")


def _mapping(value: object) -> dict[str, Any]:
    return (
        {str(k): v for k, v in cast(dict[object, Any], value).items()}
        if isinstance(value, dict)
        else {}
    )


def _steps(job: dict[str, Any]) -> list[dict[str, Any]]:
    raw = job.get("steps")
    return [_mapping(s) for s in cast(list[object], raw)] if isinstance(raw, list) else []


def _on(data: dict[str, Any]) -> object:
    # YAML reads a bare `on:` key as the boolean True, which _mapping turns into "True".
    return data.get("on", data.get("True"))


def _triggers(data: dict[str, Any]) -> set[str]:
    on = _on(data)
    if isinstance(on, str):
        return {on}
    if isinstance(on, dict | list):
        return {str(t) for t in cast(dict[object, object] | list[object], on)}
    return set()


def _push_filter(data: dict[str, Any], name: str) -> list[str]:
    push = _mapping(_mapping(_on(data)).get("push"))
    branches = push.get("branches")
    paths = push.get("paths")
    problems: list[str] = []
    if branches != PUSH_BRANCHES:
        problems.append(f"{name}: push filter branches must be exactly main, got {branches}")
    if not isinstance(paths, list) or not paths:
        problems.append(f"{name}: push filter paths missing")
    else:
        extra = sorted({str(p) for p in cast(list[object], paths)} - PUSH_PATHS)
        problems += [f"{name}: push filter path {p} is not allowed" for p in extra]
    problems += [
        f"{name}: push filter {k} is not allowed" for k in sorted(set(push) - {"branches", "paths"})
    ]
    return problems


def _launcher_from_release(steps: list[dict[str, Any]], name: str) -> list[str]:
    runs = [str(s.get("run", "")) for s in steps]
    build = next((i for i, r in enumerate(runs) if "python -m tools.site build" in r), None)
    swap = next(
        (
            i
            for i, r in enumerate(runs)
            if "gh release list" in r and "rm -rf launcher" in r and "-- launcher" in r
        ),
        None,
    )
    if build is None or swap is None or swap > build:
        return [f"{name}: the launcher step must take launcher/ from the newest release first"]
    return []


def _newest_main(steps: list[dict[str, Any]], name: str) -> list[str]:
    checkouts = [s for s in steps if str(s.get("uses", "")).startswith(CHECKOUT)]
    if len(checkouts) == 1 and _mapping(checkouts[0].get("with")).get("ref") == "main":
        return []
    return [f"{name}: the checkout step must take the newest main (ref: main)"]


def check_workflow(path: Path) -> list[str]:
    name = path.name
    source = path.read_text(encoding="utf-8")
    data = _mapping(yaml.safe_load(source))
    if not data:
        return [f"{name}: not a workflow"]
    triggers = _triggers(data)
    problems = [f"{name}: trigger {t} is not allowed" for t in sorted(triggers - TRIGGERS)]
    problems += [f"{name}: trigger {t} missing" for t in sorted(TRIGGERS - triggers)]
    if "push" in triggers:
        problems += _push_filter(data, name)

    perms = {k: str(v) for k, v in _mapping(data.get("permissions")).items()}
    if not perms:
        problems.append(f"{name}: top-level permissions missing")
    for key, value in sorted(perms.items()):
        if PERMISSIONS.get(key) != value:
            problems.append(f"{name}: permission {key}: {value} is not allowed")
    for key, value in PERMISSIONS.items():
        if perms.get(key) != value:
            problems.append(f"{name}: permission {key}: {value} missing")

    jobs = {k: _mapping(v) for k, v in _mapping(data.get("jobs")).items()}
    problems += [
        f"{name}: job {j} sets its own permissions"
        for j, job in jobs.items()
        if "permissions" in job
    ]
    deploying = [
        j for j in jobs.values() if any(DEPLOY in str(s.get("uses", "")) for s in _steps(j))
    ]
    if len(deploying) != 1:
        return [*problems, f"{name}: needs exactly one job that deploys to Pages"]
    job = deploying[0]
    if str(job.get("if", "")).replace('"', "'") != "github.ref == 'refs/heads/main'":
        problems.append(f"{name}: the deploy job must run only on refs/heads/main")
    steps = _steps(job)
    if not any("python -m tools.site build" in str(s.get("run", "")) for s in steps):
        problems.append(f"{name}: no step runs python -m tools.site build")
    problems += _newest_main(steps, name)
    problems += _launcher_from_release(steps, name)
    tail = [str(s.get("uses", "")) for s in steps[-2:]]
    if len(tail) != 2 or not tail[0].startswith(UPLOAD) or not tail[1].startswith(DEPLOY):
        problems.append(f"{name}: the last two steps must upload the Pages artifact and deploy it")
    for step in steps:
        uses = str(step.get("uses", ""))
        if uses and not uses.startswith("./") and not _PINNED.match(uses):
            problems.append(f"{name}: {uses} is not pinned to a commit SHA")
    if "secrets." in source:
        problems.append(f"{name}: references secrets")
    return problems
