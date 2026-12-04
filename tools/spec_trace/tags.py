"""Collect ``@pytest.mark.spec`` tags with a static AST scan (spec SPT-002)."""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from pathlib import Path

from tools.spec_trace.specs import SCENARIO_ID_FULL_RE, short_hash


@dataclass(frozen=True)
class TaggedTest:
    node_id: str
    source_hash: str
    ids: tuple[str, ...]
    junit_key: tuple[str, str]  # (classname, name) as pytest writes them in JUnit XML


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
    """Scan ``root/tests/**/test_*.py`` for spec tags."""
    scan = TagScan()
    tests_dir = root / "tests"
    if tests_dir.is_dir():
        for path in sorted(tests_dir.rglob("test_*.py")):
            scan_file(path, path.relative_to(root).as_posix(), scan)
    return scan
