"""The production image contract (spec CTR-001): a static check of the `runtime` stage.

It parses the ``Containerfile`` without building it, so it runs in the gate without a container
runtime. Run it with ``uv run python -m tools.image_contract [Containerfile]``.
"""

from __future__ import annotations

import json
import re
import shlex
import sys
from dataclasses import dataclass, field
from pathlib import Path

RUNTIME_STAGE = "runtime"
USER_ID = "10001"
PORT = "8443"
DATA_DIR = "/state"
DEV_RELOAD = "AUTODO_DEV_RELOAD"
FORBIDDEN_TOOLS = (
    "uv",
    "uvx",
    "node",
    "nodejs",
    "npm",
    "git",
    "gcc",
    "g++",
    "clang",
    "build-essential",
    "make",
    "pass",
    "gnupg",
    "gnupg2",
    "gpg",
)
FORBIDDEN_STAGES = ("uv", "node")
SECRET_NAME = re.compile(r"PASSWORD|SECRET|TOKEN|KEY", re.IGNORECASE)
DIGEST = re.compile(r"@sha256:[0-9a-f]{64}\b")
SHA256 = re.compile(r"(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])")
SEMVER = re.compile(r"(?<![\d.])\d+\.\d+\.\d+(?![\d.])")


@dataclass
class Instruction:
    line: int
    keyword: str
    args: str


@dataclass
class Stage:
    name: str
    base: str
    line: int
    instructions: list[Instruction] = field(default_factory=list[Instruction])


def parse(text: str) -> list[Stage]:
    """Split a Containerfile into stages of instructions, joining continuation lines."""
    stages: list[Stage] = []
    logical: list[tuple[int, str]] = []
    start, buffer = 0, ""
    for number, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip()
        if not buffer and (not stripped or stripped.startswith("#")):
            continue
        if buffer and stripped.startswith("#"):
            continue
        if not buffer:
            start = number
        if stripped.endswith("\\"):
            buffer += stripped[:-1] + " "
            continue
        logical.append((start, buffer + stripped))
        buffer = ""
    if buffer:
        logical.append((start, buffer))
    for number, line in logical:
        keyword, _, args = line.partition(" ")
        keyword = keyword.upper()
        args = args.strip()
        if keyword == "FROM":
            parts = args.split()
            name = parts[2] if len(parts) >= 3 and parts[1].upper() == "AS" else ""
            stages.append(Stage(name, parts[0] if parts else "", number))
        elif stages:
            stages[-1].instructions.append(Instruction(number, keyword, args))
    return stages


def _words(args: str) -> list[str]:
    """The words of an exec-form (JSON) or shell-form argument."""
    if args.startswith("["):
        try:
            value = json.loads(args)
        except json.JSONDecodeError:
            return args.split()
        if isinstance(value, list):
            return [str(v) for v in value]  # pyright: ignore[reportUnknownArgumentType, reportUnknownVariableType]
    try:
        return shlex.split(args)
    except ValueError:
        return args.split()


def _base_pinned(stages: list[Stage], stage: Stage) -> bool:
    by_name = {s.name: s for s in stages if s.name}
    seen: set[str] = set()
    base = stage.base
    while base in by_name and base not in seen:
        seen.add(base)
        base = by_name[base].base
    return DIGEST.search(base) is not None


def _assignments(args: str) -> dict[str, str]:
    """Names and values of an ENV or ARG instruction (both ``K=V …`` and ``K V`` forms)."""
    words = _words(args)
    if len(words) >= 2 and "=" not in words[0]:
        return {words[0]: " ".join(words[1:])}
    result: dict[str, str] = {}
    for word in words:
        name, _, value = word.partition("=")
        result[name] = value
    return result


def _installed(args: str) -> list[str]:
    """Package names that a RUN installs with apt-get, apt, apk or pip."""
    packages: list[str] = []
    for command in re.split(r"&&|;|\|\|", args):
        words = command.split()
        for index, word in enumerate(words):
            if (
                word.endswith(("apt-get", "apt", "apk", "pip", "pip3"))
                and "install" in words[index + 1 :]
            ):
                after = words[words.index("install", index + 1) + 1 :]
                packages.extend(w.split("=")[0] for w in after if not w.startswith("-"))
                break
    return packages


def check_runtime(text: str) -> list[str]:
    """Every broken CTR-001 rule, each naming its line. Empty means the stage complies."""
    stages = parse(text)
    runtime = next((s for s in stages if s.name == RUNTIME_STAGE), None)
    if runtime is None:
        return [f"no `{RUNTIME_STAGE}` stage"]
    problems: list[str] = []
    if not _base_pinned(stages, runtime):
        problems.append(f"line {runtime.line}: the base image is not pinned by digest")
    last: dict[str, Instruction] = {}
    env: dict[str, str] = {}
    for ins in runtime.instructions:
        last[ins.keyword] = ins
        if ins.keyword == "VOLUME":
            problems.append(
                f"line {ins.line}: declares a VOLUME; /state must be mounted explicitly"
            )
        if ins.keyword in ("ENV", "ARG"):
            for name, value in _assignments(ins.args).items():
                if ins.keyword == "ENV":
                    env[name] = value
                if SECRET_NAME.search(name):
                    problems.append(f"line {ins.line}: {ins.keyword} {name} looks like a secret")
                if name == DEV_RELOAD:
                    problems.append(
                        f"line {ins.line}: {ins.keyword} {name} turns on dev reload (DEV-002.b)"
                    )
        if ins.keyword == "RUN":
            for package in _installed(ins.args):
                if package in FORBIDDEN_TOOLS:
                    problems.append(f"line {ins.line}: installs development tool {package}")
        if ins.keyword == "COPY":
            source = re.search(r"--from=(\S+)", ins.args)
            if source and source.group(1) in FORBIDDEN_STAGES:
                problems.append(f"line {ins.line}: copies from the {source.group(1)} image")
    entry = last.get("ENTRYPOINT")
    if entry is None or not _words(entry.args) or Path(_words(entry.args)[0]).name != "tini":
        problems.append("the entrypoint is not tini")
    user = last.get("USER")
    if user is None or user.args.split(":")[0] != USER_ID:
        problems.append(f"the user is not uid {USER_ID}")
    ports = [
        p.split("/")[0]
        for i in runtime.instructions
        if i.keyword == "EXPOSE"
        for p in i.args.split()
    ]
    if ports != [PORT]:
        problems.append(f"the exposed ports are {ports or 'none'}, not only {PORT}")
    if env.get("AUTODO_DATA_DIR") != DATA_DIR:
        problems.append(f"AUTODO_DATA_DIR is not {DATA_DIR}")
    cmd = last.get("CMD")
    if cmd is None or _words(cmd.args) != ["autodo", "run"]:
        problems.append("the command is not `autodo run`")
    health = last.get("HEALTHCHECK")
    if health is None or "autodo healthcheck" not in " ".join(
        _words(health.args.split("CMD", 1)[-1].strip())
    ):
        problems.append("no HEALTHCHECK runs `autodo healthcheck`")
    problems.extend(_check_pinned_download(runtime, PROTON_CLI))
    if any("restic" in i.args for i in runtime.instructions if i.keyword == "RUN"):
        problems.append("restic is installed; it was removed with the backup target (CTR-009.b)")
    return problems


VERSION_ARG = "AUTODO_VERSION"
VERSION_LABEL = "org.opencontainers.image.version"


def check_version_label(text: str) -> list[str]:
    """The runtime stage labels the image with the version build argument (REL-001.c)."""
    runtime = next((s for s in parse(text) if s.name == RUNTIME_STAGE), None)
    if runtime is None:
        return [f"no `{RUNTIME_STAGE}` stage"]
    args = {n for i in runtime.instructions if i.keyword == "ARG" for n in _assignments(i.args)}
    labels = {
        name: value
        for i in runtime.instructions
        if i.keyword == "LABEL"
        for name, value in _assignments(i.args).items()
    }
    problems: list[str] = []
    if VERSION_ARG not in args:
        problems.append(f"the runtime stage declares no ARG {VERSION_ARG}")
    if labels.get(VERSION_LABEL) not in (f"${{{VERSION_ARG}}}", f"${VERSION_ARG}"):
        problems.append(f"the label {VERSION_LABEL} is not set from ${VERSION_ARG}")
    return problems


PROTON_CLI = "proton-drive"


def _check_pinned_download(stage: Stage, tool: str) -> list[str]:
    """``tool`` is downloaded at an exact version and checked against a SHA-256 (CTR-009.b)."""
    values: dict[str, str] = {}
    for ins in stage.instructions:
        if ins.keyword in ("ARG", "ENV"):
            values.update(_assignments(ins.args))
    runs = [i for i in stage.instructions if i.keyword == "RUN" and tool in i.args]
    if not runs:
        return [f"{tool} is not installed"]
    problems: list[str] = []
    for ins in runs:
        text = ins.args
        for name, value in values.items():
            text = text.replace(f"${{{name}}}", value).replace(f"${name}", value)
        if tool not in text or "http" not in text:
            continue
        if not SEMVER.search(text):
            problems.append(f"line {ins.line}: the {tool} download names no exact version")
        if not ("sha256sum" in text and SHA256.search(text) and re.search(r"(-c|--check)\b", text)):
            problems.append(
                f"line {ins.line}: the {tool} download is not checked against a SHA-256"
            )
    if not problems and not any("http" in i.args for i in runs):
        problems.append(f"{tool} is not downloaded at a pinned version")
    return problems


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    path = Path(args[0] if args else "Containerfile")
    text = path.read_text(encoding="utf-8")
    problems = [*check_runtime(text), *check_version_label(text)]
    for problem in problems:
        print(f"{path}: {problem}")
    if not problems:
        print(f"{path}: the runtime stage meets the image contract")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
