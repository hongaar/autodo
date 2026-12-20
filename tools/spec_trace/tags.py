"""Collect spec tags with a static scan (spec SPT-002): pytest marks, frontend ``spec([...])`` calls
and Android ``@Spec(...)`` annotations."""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from pathlib import Path

from tools.spec_trace.specs import SCENARIO_ID_FULL_RE, short_hash


@dataclass(frozen=True)
class TaggedTest:
    node_id: str
    source_hash: str
    ids: tuple[str, ...]
    junit_key: tuple[str, str]  # (classname, name) as pytest writes them in JUnit XML
    run_elsewhere: bool = False
    """An Android test: CI runs it in its own job, so it counts without a result (SPT-002.d)."""


@dataclass
class TagScan:
    tests: list[TaggedTest] = field(default_factory=lambda: [])
    malformed: list[tuple[str, str]] = field(default_factory=lambda: [])  # (node id, bad value)

    def coverage(self) -> dict[str, list[TaggedTest]]:
        by_id: dict[str, list[TaggedTest]] = {}
        for test in self.tests:
            for sid in test.ids:
                by_id.setdefault(sid, []).append(test)
        return by_id


def _is_spec_mark(node: ast.expr) -> ast.Call | None:
    """Return the call node if ``node`` is ``pytest.mark.spec(...)`` or ``mark.spec(...)``."""
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    if isinstance(func, ast.Attribute) and func.attr == "spec":
        value = func.value
        if isinstance(value, ast.Attribute) and value.attr == "mark":
            return node
        if isinstance(value, ast.Name) and value.id == "mark":
            return node
    return None


def _marks_from(exprs: list[ast.expr]) -> list[ast.Call]:
    calls: list[ast.Call] = []
    for expr in exprs:
        items = expr.elts if isinstance(expr, ast.List | ast.Tuple) else [expr]
        for item in items:
            if (call := _is_spec_mark(item)) is not None:
                calls.append(call)
    return calls


def _values(calls: list[ast.Call], node_id: str, scan: TagScan) -> list[str]:
    ids: list[str] = []
    for call in calls:
        for arg in call.args:
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                if SCENARIO_ID_FULL_RE.match(arg.value):
                    ids.append(arg.value)
                else:
                    scan.malformed.append((node_id, arg.value))
            else:
                scan.malformed.append((node_id, ast.unparse(arg)))
    return ids


def _module_marks(tree: ast.Module) -> list[ast.Call]:
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "pytestmark" for t in stmt.targets
        ):
            return _marks_from([stmt.value])
    return []


def _add_test(
    scan: TagScan,
    source: str,
    func: ast.FunctionDef | ast.AsyncFunctionDef,
    node_id: str,
    junit_key: tuple[str, str],
    inherited: list[ast.Call],
) -> None:
    ids = _values([*inherited, *_marks_from(func.decorator_list)], node_id, scan)
    if not ids:
        return
    segment = ast.get_source_segment(source, func) or ""
    unique = tuple(dict.fromkeys(ids))
    scan.tests.append(TaggedTest(node_id, short_hash(segment), unique, junit_key))


def scan_file(path: Path, rel: str, scan: TagScan) -> None:
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=rel)
    module_dotted = rel.removesuffix(".py").replace("/", ".")
    module_marks = _module_marks(tree)

    for stmt in tree.body:
        if isinstance(stmt, ast.FunctionDef | ast.AsyncFunctionDef) and stmt.name.startswith(
            "test"
        ):
            node_id = f"{rel}::{stmt.name}"
            _add_test(scan, source, stmt, node_id, (module_dotted, stmt.name), module_marks)
        elif isinstance(stmt, ast.ClassDef) and stmt.name.startswith("Test"):
            class_marks = [*module_marks, *_marks_from(stmt.decorator_list)]
            for member in stmt.body:
                if isinstance(member, ast.FunctionDef | ast.AsyncFunctionDef) and (
                    member.name.startswith("test")
                ):
                    node_id = f"{rel}::{stmt.name}::{member.name}"
                    key = (f"{module_dotted}.{stmt.name}", member.name)
                    _add_test(scan, source, member, node_id, key, class_marks)


def scan_tests(root: Path) -> TagScan:
    """Scan ``root/tests/**/test_*.py`` and the frontend tests for spec tags."""
    scan = TagScan()
    tests_dir = root / "tests"
    if tests_dir.is_dir():
        for path in sorted(tests_dir.rglob("test_*.py")):
            scan_file(path, path.relative_to(root).as_posix(), scan)
    scan_frontend(root, scan)
    scan_android(root, scan)
    return scan


_FRONTEND_CALL = re.compile(r"(?<![\w.])spec\(\s*\[")
_STRING = re.compile(r"\"((?:[^\"\\\n]|\\.)*)\"")


def _call_end(source: str, start: int) -> int:
    """Return the index just past the parenthesis that closes the call opened at ``start``."""
    depth = 0
    quote = ""
    index = start
    while index < len(source):
        char = source[index]
        if quote:
            if char == "\\":
                index += 1
            elif char == quote:
                quote = ""
        elif char in "\"'`":
            quote = char
        elif char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
            if depth == 0:
                return index + 1
        index += 1
    return len(source)


def scan_frontend_file(path: Path, rel: str, junit_class: str, scan: TagScan) -> None:
    """Collect ``spec(["ID", ...], "name", ...)`` calls from a frontend test (SPT-002.c)."""
    source = path.read_text(encoding="utf-8")
    for match in _FRONTEND_CALL.finditer(source):
        open_paren = match.start() + len("spec")
        end = _call_end(source, open_paren)
        call = source[match.start() : end]
        list_end = call.index("]")
        listed = call[call.index("[") + 1 : list_end]
        name_match = _STRING.match(call[list_end + 1 :].lstrip(" \n,"))
        name = name_match.group(1) if name_match else ""
        node_id = f"{rel}::{name or match.start()}"
        ids: list[str] = []
        for part in (p.strip() for p in listed.split(",")):
            if not part:
                continue
            literal = _STRING.fullmatch(part)
            if literal and SCENARIO_ID_FULL_RE.match(literal.group(1)):
                ids.append(literal.group(1))
            else:
                scan.malformed.append((node_id, part))
        if ids and name:
            unique = tuple(dict.fromkeys(ids))
            scan.tests.append(TaggedTest(node_id, short_hash(call), unique, (junit_class, name)))
        elif ids:
            scan.malformed.append((node_id, "the test name must be a literal string"))


def scan_frontend(root: Path, scan: TagScan) -> None:
    """Scan ``root/frontend/src/**/*.test.ts(x)`` for spec tags."""
    src = root / "frontend" / "src"
    if not src.is_dir():
        return
    for path in sorted([*src.rglob("*.test.ts"), *src.rglob("*.test.tsx")]):
        if "node_modules" in path.parts:
            continue
        rel = path.relative_to(root).as_posix()
        scan_frontend_file(path, rel, path.relative_to(root / "frontend").as_posix(), scan)


_KOTLIN_SPEC = re.compile(r"@Spec\(")
_KOTLIN_FUN = re.compile(r"\bfun\s+(?:`([^`]+)`|(\w+))\s*\(")
_KOTLIN_CLASS = re.compile(r"\bclass\s+(\w+)")
_KOTLIN_PACKAGE = re.compile(r"^\s*package\s+([\w.]+)", re.MULTILINE)


def scan_android_file(path: Path, rel: str, scan: TagScan) -> None:
    """Collect ``@Spec("ID", ...)`` on the test functions of an Android unit test (SPT-002.d)."""
    source = path.read_text(encoding="utf-8")
    package = _KOTLIN_PACKAGE.search(source)
    prefix = f"{package.group(1)}." if package else ""
    for match in _KOTLIN_SPEC.finditer(source):
        end = _call_end(source, match.end() - 1)
        listed = source[match.end() : end - 1]
        fun = _KOTLIN_FUN.search(source, end)
        name = (fun.group(1) or fun.group(2)) if fun else ""
        classes = list(_KOTLIN_CLASS.finditer(source, 0, match.start()))
        owner = classes[-1].group(1) if classes else path.stem
        node_id = f"{rel}::{owner}::{name or match.start()}"
        ids: list[str] = []
        for part in (p.strip() for p in listed.split(",")):
            if not part:
                continue
            literal = _STRING.fullmatch(part)
            if literal and SCENARIO_ID_FULL_RE.match(literal.group(1)):
                ids.append(literal.group(1))
            else:
                scan.malformed.append((node_id, part))
        if not ids or fun is None:
            continue
        body = source.find("{", fun.end())
        segment = source[match.start() : _call_end(source, body) if body >= 0 else fun.end()]
        unique = tuple(dict.fromkeys(ids))
        key = (f"{prefix}{owner}", name)
        scan.tests.append(TaggedTest(node_id, short_hash(segment), unique, key, run_elsewhere=True))


def scan_android(root: Path, scan: TagScan) -> None:
    """Scan ``root/android/*/src/test/**/*.kt`` for spec tags."""
    android = root / "android"
    if not android.is_dir():
        return
    for path in sorted(android.glob("*/src/test/**/*.kt")):
        scan_android_file(path, path.relative_to(root).as_posix(), scan)
