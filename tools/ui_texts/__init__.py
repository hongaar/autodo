"""Checks that every visible text of the web UI comes from the key table (LNG-002.a).

- Templates: any text between tags, any visible attribute (``title``, ``aria-label``,
  ``placeholder``, ``alt``) with letters, and any string literal in a Jinja expression that reads
  like words for people, written in place instead of taken from ``t()``.
- Keys: every ``t("…")``, ``tn("…")``, ``text("…")`` and ``textn("…")`` key used in the templates,
  the web adapter's Python code and the static scripts exists in ``texts.py``, has both an English
  and a Dutch text with the same fields, and every key in the table is used.
- Messages: every refusal raised in ``src/autodo`` has a ``msg.*`` key whose English text matches
  it, so core's English refusals can be shown in Dutch.

Run ``uv run python -m tools.ui_texts [template or file …]`` to list the problems.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Iterable
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

from jinja2 import Environment, nodes

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "src" / "autodo" / "adapters" / "web"
TEMPLATES = WEB / "templates"
STATIC = WEB / "static"
SRC = ROOT / "src" / "autodo"

VISIBLE_ATTRS = frozenset(
    {"title", "aria-label", "placeholder", "alt", "aria-description", "aria-roledescription"}
)
LETTERS = re.compile(r"[A-Za-z]{2,}")
JINJA = re.compile(r"\{\{.*?\}\}|\{%.*?%\}|\{#.*?#\}", re.S)
WORDY = re.compile(r"[A-Z][a-z]+|[a-z]{2,} [a-z]{2,}|[a-z][.?!:]$")
NOT_WORDS = re.compile(r"^[a-z0-9_:\-/\[\]. ]+$|^[A-Z0-9_\-]+$|^[#/.]")
"""CSS classes, ids, paths and codes are not words for people."""

KEY_CALL = re.compile(r"""\b(t|tn|text|textn|L|T)\(\s*["']([a-z0-9_.\-]+)["']""")
FIELD = re.compile(r"\{(\w*)\}")

REFUSALS = frozenset(
    {
        "ActionRefused",
        "CloudRefused",
        "FxRejected",
        "ReleaseCheckRejected",
        "SetupRejected",
        "NetWorthRejected",
        "FeedRefused",
        "TodoRejected",
        "Rejected",
        "PolicyRejected",
        "ConnectionRejected",
        "KnownValueRejected",
        "LedgerRejected",
        "MoneyRejected",
        "ScopeRejected",
        "SubjectRejected",
        "LinkRejected",
        "KeyRejected",
        "Refused",
        "DeclarationRejected",
        "InboxRefused",
    }
)
"""Exceptions whose message is shown to people (their docstrings say "user-facing")."""


@dataclass(frozen=True, order=True)
class Problem:
    file: str
    line: int
    what: str

    def __str__(self) -> str:
        return f"{self.file}:{self.line}: {self.what}"


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _mask(source: str) -> str:
    """The template with every Jinja construct replaced by a placeholder, keeping lines."""
    return JINJA.sub(lambda m: "\x00" + "\n" * m.group(0).count("\n"), source)


class _Scanner(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.found: list[tuple[int, str]] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style"):
            self._skip += 1
        for name, value in attrs:
            if name in VISIBLE_ATTRS and value and LETTERS.search(value.replace("\x00", " ")):
                self.found.append((self.getpos()[0], f'{name}="{value.replace(chr(0), "…")}"'))

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style"):
            self._skip = max(0, self._skip - 1)

    def handle_data(self, data: str) -> None:
        if self._skip:
            return
        visible = data.replace("\x00", " ").strip()
        if LETTERS.search(visible):
            self.found.append((self.getpos()[0], visible[:80]))


def _wordy(value: str) -> bool:
    return bool(LETTERS.search(value) and WORDY.search(value) and not NOT_WORDS.match(value))


def template_problems(path: Path) -> list[Problem]:
    """Visible text written in place in one template (LNG-002.a)."""
    source = path.read_text()
    problems: list[Problem] = []
    scanner = _Scanner()
    scanner.feed(_mask(source))
    scanner.close()
    for line, what in scanner.found:
        problems.append(Problem(_rel(path), line, f"text not from the table: {what!r}"))
    tree = Environment(extensions=["jinja2.ext.do"], autoescape=True).parse(source)
    allowed = _key_args(tree)
    for node in tree.find_all(nodes.Const):
        value = node.value
        if isinstance(value, str) and id(node) not in allowed and _wordy(value):
            problems.append(Problem(_rel(path), node.lineno, f"text not from the table: {value!r}"))
    return problems


def _key_args(tree: nodes.Template) -> set[int]:
    """String constants that are keys or tests rather than text: arguments of ``t()`` and
    friends, and the value of keyword arguments that are not shown."""
    keys: set[int] = set()
    for call in tree.find_all(nodes.Call):
        func = call.node
        name = func.name if isinstance(func, nodes.Name) else getattr(func, "attr", "")
        if name in ("t", "tn", "text", "textn", "L", "icon") and call.args:
            first = call.args[0]
            if isinstance(first, nodes.Const):
                keys.add(id(first))
    for compare in tree.find_all(nodes.Compare):
        for const in compare.find_all(nodes.Const):
            keys.add(id(const))
    for getitem in tree.find_all(nodes.Getitem):
        if isinstance(getitem.arg, nodes.Const):
            keys.add(id(getitem.arg))
    for call in tree.find_all(nodes.Call):
        func = call.node
        if getattr(func, "attr", "") in ("get", "startswith", "endswith", "removeprefix"):
            for arg in call.args[:1]:
                if isinstance(arg, nodes.Const):
                    keys.add(id(arg))
    return keys


def used_keys(paths: Iterable[Path]) -> dict[str, list[tuple[str, int]]]:
    """Every key passed to ``t()``, ``tn()``, ``text()``, ``textn()`` or the scripts' ``T()``."""
    used: dict[str, list[tuple[str, int]]] = {}
    for path in paths:
        source = path.read_text()
        for found in KEY_CALL.finditer(source):
            func, key = found.group(1), found.group(2)
            number = source.count("\n", 0, found.start()) + 1
            key = f"js.{key}" if func == "T" else key
            names = [f"{key}.one", f"{key}.other"] if func in ("tn", "textn") else [key]
            for name in names:
                used.setdefault(name, []).append((_rel(path), number))
    return used


def _fields(text: str) -> set[str]:
    return set(FIELD.findall(text.replace("{{", "").replace("}}", "")))


def _template_of(node: ast.expr, constants: dict[str, str]) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name) and node.id in constants:
        return constants[node.id]
    if isinstance(node, ast.JoinedStr):
        out = ""
        for value in node.values:
            if isinstance(value, ast.Constant):
                out += str(value.value).replace("{", "{{").replace("}", "}}")
            elif isinstance(value, ast.FormattedValue):
                inner = value.value
                if isinstance(inner, ast.Name) and inner.id in constants:
                    out += constants[inner.id]
                else:
                    out += "{}"
        return out
    return None


def _constants(tree: ast.Module) -> dict[str, str]:
    return {
        target.id: node.value.value
        for node in tree.body
        if isinstance(node, ast.Assign)
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
        for target in node.targets
        if isinstance(target, ast.Name)
    }


def core_strings() -> set[str]:
    """The shape of every string and f-string outside the web adapter: a ``msg.*`` key whose
    English is one of them is in use, also when it reaches the page another way than a raise
    (a refusal reason kept on a record, a constant shown through ``message()``)."""
    found: set[str] = set()
    for path in sorted(SRC.rglob("*.py")):
        if WEB in path.parents:
            continue
        tree = ast.parse(path.read_text())
        constants = _constants(tree)
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant | ast.JoinedStr):
                text = _template_of(node, constants)
                if text and LETTERS.search(text):
                    found.add(_shape(text))
    return found


def refusal_messages() -> dict[str, list[tuple[str, int]]]:
    """The English refusals raised in ``src/autodo``, with ``{}`` for each value."""
    found: dict[str, list[tuple[str, int]]] = {}
    for path in sorted(SRC.rglob("*.py")):
        tree = ast.parse(path.read_text())
        constants = {
            target.id: node.value.value
            for node in tree.body
            if isinstance(node, ast.Assign)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
            for target in node.targets
            if isinstance(target, ast.Name)
        }
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call)):
                continue
            func = node.exc.func
            name = (
                func.id
                if isinstance(func, ast.Name)
                else func.attr
                if isinstance(func, ast.Attribute)
                else ""
            )
            if name not in REFUSALS or not node.exc.args:
                continue
            text = _template_of(node.exc.args[0], constants)
            if text is not None and LETTERS.search(text):
                found.setdefault(text, []).append((_rel(path), node.lineno))
    return found


def _shape(text: str) -> str:
    """A message with every field as ``{}`` and without a closing full stop, for matching."""
    return FIELD.sub("{}", text.replace("{{", "{").replace("}}", "}")).strip().rstrip(".")


def table_problems(
    texts: dict[str, tuple[str, str]], used: dict[str, list[tuple[str, int]]]
) -> list[Problem]:
    problems: list[Problem] = []
    table = _rel(WEB / "texts.py")
    for key, places in sorted(used.items()):
        if key not in texts:
            file, line = places[0]
            problems.append(Problem(file, line, f"key {key!r} is not in texts.py"))
    messages = refusal_messages()
    shapes = {_shape(m) for m in messages}
    strings = core_strings()
    for key, pair in sorted(texts.items()):
        english, dutch = pair
        if not english.strip() or not dutch.strip():
            problems.append(
                Problem(table, 0, f"key {key!r} needs both an English and a Dutch text")
            )
        elif not _fields(dutch) <= _fields(english):
            # Dutch may leave out an English-only field, such as a plural ending.
            problems.append(Problem(table, 0, f"key {key!r} has a Dutch field English lacks"))
        if key in used:
            continue
        if key.startswith("msg.") and (_shape(english) in shapes or _shape(english) in strings):
            continue
        problems.append(Problem(table, 0, f"key {key!r} is not used"))
    known = {_shape(english) for key, (english, _) in texts.items() if key.startswith("msg.")}
    for text, places in sorted(messages.items()):
        if _shape(text) not in known:
            file, line = places[0]
            problems.append(Problem(file, line, f"refusal without a msg.* key: {text!r}"))
    return problems


SENTENCE = re.compile(r"^[A-Z][a-z']*( [A-Za-z'][\w'\u2019-]*)+[.?!:…]?$|^[A-Z][a-z]+$")


def python_problems(path: Path) -> list[Problem]:
    """Words for people written in place in the web adapter's Python code: string literals that
    read like a sentence or a label, outside docstrings and lines marked ``# text-ok``."""
    source = path.read_text()
    tree = ast.parse(source)
    lines = source.splitlines()
    docstrings: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                docstrings.add(id(body[0].value))
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            docstrings.add(id(node.value))  # attribute docstrings
    keyed: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and node.args:
            func = node.func
            name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
            if name in (
                "t",
                "tn",
                "text",
                "textn",
                "L",
                "message",
                "getLogger",
                "exception",
                "info",
                "warning",
                "error",
                "debug",
                "Annotated",
                "Form",
                "Query",
                "get",
                "post",
                "route",
                "icon",
                "TemplateResponse",
                "render",
            ):
                for arg in node.args[:2]:
                    keyed.add(id(arg))
    problems: list[Problem] = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
            continue
        if id(node) in docstrings or id(node) in keyed:
            continue
        value = node.value.strip()
        if not value or not SENTENCE.match(value) or len(value) < 3:
            continue
        line = lines[node.lineno - 1] if node.lineno <= len(lines) else ""
        if "text-ok" in line:
            continue
        problems.append(
            Problem(_rel(path), node.lineno, f"text not from the table: {value[:80]!r}")
        )
    return problems


def code_paths() -> list[Path]:
    """The files whose key calls count as uses: templates, the web adapter and its scripts."""
    paths = sorted(TEMPLATES.glob("*.html"))
    paths += sorted(p for p in WEB.glob("*.py") if p.name != "texts.py")
    paths += sorted(STATIC.glob("*.js"))
    return paths


def all_problems() -> list[Problem]:
    from autodo.adapters.web.texts import TEXTS

    problems: list[Problem] = []
    for path in sorted(TEMPLATES.glob("*.html")):
        problems += template_problems(path)
    for path in sorted(WEB.glob("*.py")):
        if path.name not in ("texts.py", "i18n.py"):
            problems += python_problems(path)
    problems += table_problems(TEXTS, used_keys(code_paths()))
    return sorted(problems)
