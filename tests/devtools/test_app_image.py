"""The app is built into the image and the runtime holds no Node (UIX-022.b): a static check of
the Containerfile, as for the image contract."""

from __future__ import annotations

from pathlib import Path

import pytest

from tools.image_contract import check_runtime, parse

ROOT = Path(__file__).resolve().parents[2]
BUILT = "/build/backend/autodo/adapters/web/built"


@pytest.mark.spec("UIX-022.b")
def test_the_image_holds_the_built_app_and_no_node() -> None:
    text = (ROOT / "Containerfile").read_text(encoding="utf-8")
    stages = {s.name: s for s in parse(text)}
    frontend = stages["frontend"]
    assert any(i.keyword == "RUN" and "npm run build" in i.args for i in frontend.instructions)
    builder = [(i.keyword, i.args) for i in stages["builder"].instructions]
    copy = ("COPY", f"--from=frontend {BUILT} {BUILT}")
    sync = next(n for n, (k, a) in enumerate(builder) if k == "RUN" and "--no-editable" in a)
    assert copy in builder and builder.index(copy) < sync
    runtime = stages["runtime"]
    sources = [i.args for i in runtime.instructions if i.keyword == "COPY" and "--from=" in i.args]
    assert all("--from=frontend" not in s and "--from=node" not in s for s in sources)
    assert check_runtime(text) == []
    ignored = (ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines()
    assert "backend/autodo/adapters/web/built" in ignored
    assert "frontend/node_modules" in ignored
