"""UI tests find elements by meaning, not by look (tests/fixtures/html.py).

A test that matches class names or raw markup breaks on every restyle; it must use the helpers
in ``tests/fixtures/html.py`` (or Playwright locators by role, text or ``data-*``) instead.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UI_TESTS = [*(ROOT / "tests/integration/web").glob("*.py"), *(ROOT / "tests/e2e").glob("*.py")]
# The design rules measure classes on purpose: "every .btn has one height" is the rule itself.
ALLOWED = {"tests/e2e/test_design_rules.py"}

CLASS_IN_MARKUP = re.compile(r"""class=\\?["']""")
CLASS_LOCATOR = re.compile(r"""locator\(\s*["'][^"']*(?:^|[\s>])?\.[a-z][\w-]*""")


def test_ui_tests_do_not_match_on_classes() -> None:
    offenders: list[str] = []
    for path in UI_TESTS:
        name = path.relative_to(ROOT).as_posix()
        if name in ALLOWED:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if CLASS_IN_MARKUP.search(line) or CLASS_LOCATOR.search(line):
                offenders.append(f"{name}:{number}: {line.strip()}")
    assert not offenders, "match on data-*, role or text instead:\n" + "\n".join(offenders)


def test_the_check_catches_class_lookups() -> None:
    assert CLASS_IN_MARKUP.search("""re.search(r'<li class="job"', html)""")
    assert CLASS_LOCATOR.search("""page.locator(".user")""")
    assert CLASS_LOCATOR.search("""page.locator(".recovery-key .group")""")
    assert not CLASS_LOCATOR.search("""page.locator("[data-testid=user-name]")""")
    assert not CLASS_LOCATOR.search("""page.locator('[data-scope="Household"]')""")
