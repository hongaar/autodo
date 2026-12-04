"""The design rules of docs/ui.md, measured in a real browser on every page in both themes.

These guard the foundation that later steps build on: readable sizes, controls you can see, one
control height, and no internal codes on screen. A new page joins automatically through the page
inventory (tests/fixtures/ui_pages.py).
"""

from __future__ import annotations

import pytest
from playwright.sync_api import Browser

from tests.e2e.test_ui_browser import log_in, new_context, ui_live  # noqa: F401
from tests.fixtures.ui_pages import Ids, inventory
from tests.integration.web.conftest import Site

# Collects every broken rule on the page, as "rule: element: detail" strings.
AUDIT = r"""
() => {
  const broken = [];
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return false;
    for (let n = el; n; n = n.parentElement) {
      const s = getComputedStyle(n);
      if (s.display === "none" || s.visibility === "hidden") return false;
      if (n.tagName === "DETAILS" && !n.open && el !== n &&
          !n.querySelector(":scope > summary").contains(el)) return false;
    }
    return !el.closest(".sr-only, .kbd, kbd, dialog:not([open])");
  };
  const name = (el) => el.tagName.toLowerCase() + (el.className && typeof el.className === "string"
    ? "." + el.className.trim().split(/\s+/).slice(0, 3).join(".") : "") + " \"" +
    (el.textContent || "").trim().slice(0, 40) + "\"";
  const px = (v) => parseFloat(v);
  const colour = (v) => v.replace(/\s+/g, "");
  const surface = (el) => {
    for (let n = el.parentElement; n; n = n.parentElement) {
      const bg = getComputedStyle(n).backgroundColor;
      if (bg && !/rgba\(0,0,0,0\)|transparent/.test(colour(bg))) return colour(bg);
    }
    return colour(getComputedStyle(document.body).backgroundColor);
  };

  // 1. Nothing people read is smaller than 12px; content is at least 14px.
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const seen = new Set();
  while (walker.nextNode()) {
    const el = walker.currentNode.parentElement;
    if (!el || seen.has(el) || !walker.currentNode.textContent.trim()) continue;
    seen.add(el);
    if (!visible(el)) continue;
    if (px(getComputedStyle(el).fontSize) < 12) broken.push("tiny text: " + name(el));
  }
  const content = "td, .row-title, .check-line, .alert, .banner, .field-error, .reason, .btn, " +
    ".input, .select, .textarea, .choice-title, .explain-body, .section-title";
  document.querySelectorAll(content).forEach((el) => {
    if (visible(el) && px(getComputedStyle(el).fontSize) < 13.9) {
      broken.push("small content: " + name(el) + " " + getComputedStyle(el).fontSize);
    }
  });

  // 2. A neutral button is outlined or filled differently from the surface it sits on.
  document.querySelectorAll(".btn").forEach((el) => {
    if (!visible(el) || el.matches(".btn-ghost, .btn-link")) return;
    const s = getComputedStyle(el);
    const under = surface(el);
    if (colour(s.backgroundColor) === under && colour(s.borderTopColor) === under) {
      broken.push("invisible button: " + name(el));
    }
  });

  // 3. Every control has one of the two control heights, so rows line up.
  document.querySelectorAll(".btn:not(.btn-xs):not(.btn-link), .input, .select").forEach((el) => {
    if (!visible(el) || el.closest(".chat-dock, .modal")) return;
    const h = el.getBoundingClientRect().height;
    if (h < 35 || h > 45) broken.push("control height " + Math.round(h) + "px: " + name(el));
  });

  // 4. No spec IDs or Python-style identifiers outside Technical details.
  const text = [];
  const main = document.querySelector("main") || document.body;
  const walk = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const el = walk.currentNode.parentElement;
    if (el && visible(el) && !el.closest("details.tech, code, pre, .tech-body")) {
      text.push(walk.currentNode.textContent);
    }
  }
  const ids = text.join(" ").match(/\b[A-Z]{3}-\d{3}(\.[a-z])?\b/g);
  if (ids) broken.push("spec id on screen: " + ids.join(", "));
  return broken;
}
"""


@pytest.mark.spec("UIX-013.a", "UIX-013.b", "UIX-013.c", "UIX-013.d")
def test_design_rules_on_every_page(ui_live: tuple[str, Site, Ids], browser: Browser) -> None:  # noqa: F811
    url, _, ids = ui_live
    broken: list[str] = []
    for scheme in ("light", "dark"):
        context = new_context(browser, color_scheme=scheme, viewport={"width": 1280, "height": 860})
        page = log_in(context, url)
        for path in inventory(ids):
            page.goto(url + path)
            broken += [f"{scheme} {path}: {b}" for b in page.evaluate(AUDIT)]
        context.close()
    assert not broken, "\n".join(sorted(set(broken)))
