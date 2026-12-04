"""The contract for ``.github/workflows/site.yml`` (WWW-009): a list of problems, empty if met."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, cast

import yaml

TRIGGERS = {"workflow_dispatch", "workflow_call"}
PERMISSIONS = {"contents": "read", "pages": "write", "id-token": "write"}
UPLOAD = "actions/upload-pages-artifact@"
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


def _triggers(data: dict[str, Any]) -> set[str]:
    # YAML reads a bare `on:` key as the boolean True, which _mapping turns into "True".
    on: object = data.get("on", data.get("True"))
    if isinstance(on, str):
        return {on}
    if isinstance(on, dict | list):
        return {str(t) for t in cast(dict[object, object] | list[object], on)}
    return set()


def check_workflow(path: Path) -> list[str]:
    name = path.name
    source = path.read_text(encoding="utf-8")
    data = _mapping(yaml.safe_load(source))
    if not data:
        return [f"{name}: not a workflow"]
    triggers = _triggers(data)
    problems = [f"{name}: trigger {t} is not allowed" for t in sorted(triggers - TRIGGERS)]
    problems += [f"{name}: trigger {t} missing" for t in sorted(TRIGGERS - triggers)]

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
