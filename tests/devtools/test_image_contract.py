"""The runtime image contract (platform/container-runtime CTR-009, formerly CTR-001)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tools.image_contract import check_runtime, main

ROOT = Path(__file__).resolve().parents[2]
DIGEST = "sha256:" + "ab" * 32
SUM = "cd" * 32

GOOD = f"""\
FROM docker.io/library/python@{DIGEST} AS base

FROM base AS runtime
RUN apt-get update \\
 && apt-get install -y --no-install-recommends tini ca-certificates
ARG PROTON_DRIVE_CLI_VERSION=0.8.0
ARG PROTON_DRIVE_CLI_SHA256={SUM}
RUN python -c "fetch('https://example.com/${{PROTON_DRIVE_CLI_VERSION}}/proton-drive')" \\
 && echo "${{PROTON_DRIVE_CLI_SHA256}}  /tmp/proton-drive" | sha256sum -c -
RUN install -d -m 0700 -o 10001 -g 10001 /state
ENV PATH=/opt/venv/bin:$PATH \\
    AUTODO_DATA_DIR=/state
USER 10001
EXPOSE 8443
HEALTHCHECK --interval=30s CMD ["autodo", "healthcheck"]
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["autodo", "run"]
"""


def _with(old: str, new: str) -> str:
    assert old in GOOD, old
    return GOOD.replace(old, new)


@pytest.mark.spec("CTR-009.a")
def test_good_stage_and_repository_containerfile_pass() -> None:
    assert check_runtime(GOOD) == []
    assert check_runtime((ROOT / "Containerfile").read_text(encoding="utf-8")) == []
    assert main([str(ROOT / "Containerfile")]) == 0


@pytest.mark.spec("CTR-009.a")
@pytest.mark.parametrize(
    ("old", "new", "named"),
    [
        (f"python@{DIGEST}", "python:3.13-slim", "not pinned by digest"),
        ('ENTRYPOINT ["/usr/bin/tini", "--"]', 'ENTRYPOINT ["/bin/sh", "-c"]', "not tini"),
        ("USER 10001", "USER root", "not uid 10001"),
        ("EXPOSE 8443", "EXPOSE 8443 8080", "exposed ports"),
        ("AUTODO_DATA_DIR=/state", "AUTODO_DATA_DIR=/data", "AUTODO_DATA_DIR"),
        ('CMD ["autodo", "run"]', 'CMD ["autodo", "serve"]', "`autodo run`"),
        ('CMD ["autodo", "healthcheck"]', 'CMD ["true"]', "HEALTHCHECK"),
        ("USER 10001", "VOLUME /state\nUSER 10001", "VOLUME"),
    ],
)
def test_each_broken_rule_is_named(old: str, new: str, named: str) -> None:
    problems = check_runtime(_with(old, new))
    assert len(problems) == 1, problems
    assert named in problems[0]


@pytest.mark.spec("CTR-009.a")
def test_missing_runtime_stage() -> None:
    assert check_runtime(f"FROM python@{DIGEST} AS dev\n") == ["no `runtime` stage"]


@pytest.mark.spec("CTR-009.b")
@pytest.mark.parametrize(
    ("old", "new", "named"),
    [
        (
            "ARG PROTON_DRIVE_CLI_VERSION=0.8.0",
            "ARG PROTON_DRIVE_CLI_VERSION=latest",
            "no exact version",
        ),
        ("| sha256sum -c -", "", "not checked against a SHA-256"),
        (
            f"ARG PROTON_DRIVE_CLI_SHA256={SUM}",
            "ARG PROTON_DRIVE_CLI_SHA256=",
            "not checked against a SHA-256",
        ),
    ],
)
def test_the_proton_cli_must_be_pinned_and_verified(old: str, new: str, named: str) -> None:
    problems = check_runtime(_with(old, new))
    assert any(named in p for p in problems), problems


@pytest.mark.spec("CTR-009.b")
def test_the_proton_cli_must_be_present_and_restic_gone() -> None:
    text = (
        GOOD.split("ARG PROTON_DRIVE_CLI_VERSION")[0]
        + "USER 10001\n"
        + GOOD.split("USER 10001\n")[1]
    )
    assert "proton-drive is not installed" in check_runtime(text)
    with_restic = _with("RUN install -d", "RUN apt-get install -y restic\nRUN install -d")
    assert any("restic is installed" in p for p in check_runtime(with_restic))


@pytest.mark.spec("CTR-009.c")
@pytest.mark.parametrize(
    ("addition", "named"),
    [
        ("RUN apt-get install -y git", "development tool git"),
        ("RUN apt-get install -y --no-install-recommends gcc make", "development tool gcc"),
        ("RUN apt-get install -y pass gnupg", "development tool pass"),
        ("RUN pip install uv", "development tool uv"),
        ("COPY --from=uv /uv /usr/local/bin/", "copies from the uv image"),
        ("COPY --from=node /usr/local/bin/node /usr/local/bin/node", "copies from the node image"),
        ("ENV RESTIC_PASSWORD=hunter2", "RESTIC_PASSWORD looks like a secret"),
        ("ARG API_TOKEN", "API_TOKEN looks like a secret"),
        ("ENV SIGNING_KEY value", "SIGNING_KEY looks like a secret"),
    ],
)
def test_development_tools_and_secrets_are_refused(addition: str, named: str) -> None:
    text = _with("USER 10001", f"{addition}\nUSER 10001")
    line = text.splitlines().index(addition) + 1
    problems = check_runtime(text)
    assert problems == [f"line {line}: {named}"] or any(
        p.startswith(f"line {line}:") and named in p for p in problems
    ), problems
