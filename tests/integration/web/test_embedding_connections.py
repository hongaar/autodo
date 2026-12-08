"""Embedding model connections (CON-015)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.adapters.llm.fake import FakeFactory
from tests.fixtures.html import text
from tests.fixtures.llm import make_rig
from tests.integration.web.conftest import Site
from tests.integration.web.test_llm_pages import _make, add, cloud, events, local, post, row


@pytest.fixture
def fakes() -> FakeFactory:
    return FakeFactory()


@pytest.fixture
def llm_site(tmp_path: Path, fakes: FakeFactory) -> Iterator[Site]:
    site = _make(tmp_path, fakes)
    yield site
    site.instance.close()


@pytest.mark.spec("CON-015.a")
def test_adding_a_local_embedding_model(llm_site: Site, fakes: FakeFactory) -> None:
    fakes.model("laptop-embed").embedder = lambda _text: [0.01] * 768
    client = llm_site.logged_in()
    fields = local("laptop-embed") | {"model": "embed-local", "embedding": "on"}
    assert add(client, **fields).status_code == 200
    (added,) = [c for c in llm_site.instance.llm.connections() if c.name == "laptop-embed"]
    assert added.embedding and added.tied_instance_id == llm_site.instance.instance_id
    assert post(client, f"/connections/{added.id}/test").status_code == 200
    shown = text(row(client.get("/connections").text, "data-connection", "laptop-embed"))
    assert "for searching by meaning" in shown
    assert "This computer" in shown or "this computer" in shown
    assert "Reachable" in shown or "reachable" in shown
    assert "vector length 768" in shown
    assert any("embedding model" in e for e in events(llm_site))


@pytest.mark.spec("CON-015.b")
def test_anthropic_cannot_be_an_embedding_model(llm_site: Site) -> None:
    client = llm_site.logged_in()
    fields = cloud("cloud-embed") | {"kind": "anthropic", "embedding": "on"}
    page = add(client, **fields)
    assert page.status_code == 400
    assert "cannot be used for searching by meaning" in page.text
    assert llm_site.instance.llm.connections() == []


@pytest.mark.spec("CON-015.c")
def test_an_embedding_model_is_not_offered_in_chat(tmp_path: Path) -> None:
    rig = make_rig(tmp_path / "state")
    try:
        rig.add("local-chat", "local")
        rig.add("laptop-embed", "local", embedding=True)
        rig.policy("chat.respond", "local_first")
        assert [c.name for c in rig.instance.chat.models()] == ["local-chat"]
    finally:
        rig.instance.close()
