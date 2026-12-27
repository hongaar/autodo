"""Searching by meaning and keeping vectors current (SRH-008, SRH-009)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.adapters.llm.fake import FakeModel
from autodo.ports.llm import EmbedAnswer, EmbedRequest, Unreachable
from tests.fixtures.search import Searching, searching

CARS = ("car", "insurance", "vehicle", "policy")


def by_topic(text: str) -> list[float]:
    """Texts about cars point one way, everything else another (a synthetic embedding)."""
    words = text.lower()
    return [1.0, 0.0] if any(w in words for w in CARS) else [0.0, 1.0]


@pytest.fixture
def s(tmp_path: Path) -> Iterator[Searching]:
    with searching(tmp_path) as found:
        yield found


def embedder(s: Searching, name: str = "laptop-embed") -> FakeModel:
    model = s.rig.model(name)
    model.embedder = by_topic
    s.rig.add(name, "local", embedding=True)
    return model


def run_embed(s: Searching) -> str:
    outcome = s.instance.run_job("search-embed")
    assert outcome.status.value == "succeeded", outcome.message
    return outcome.message


def vectors(s: Searching) -> list[tuple[int, str]]:
    with s.instance.store.session() as session:
        rows = session.c.exec_driver_sql("SELECT item_id, model_key FROM search_vector").all()
    return [(int(r[0]), str(r[1])) for r in rows]


# ── SRH-008 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("SRH-008.a")
def test_a_document_found_by_meaning(s: Searching) -> None:
    home = s.scope()
    embedder(s)
    s.document(home.id, "Policy for the family vehicle", "Cover from January")
    s.todo(home.id, "Water the plants")
    run_embed(s)
    found = s.search("car insurance")
    assert [h.title for h in found.hits] == ["Policy for the family vehicle"]
    assert found.meaning == ""


@pytest.mark.spec("SRH-008.b")
def test_no_embedding_model(s: Searching) -> None:
    home = s.scope()
    s.document(home.id, "Example Plumbing invoice", "Repair of the kitchen tap")
    found = s.search("plumbing", actor="user:alex", user="alex")
    assert [h.title for h in found.hits] == ["Example Plumbing invoice"]
    assert "no model for it is set up" in found.meaning
    assert s.rig.attempts() == []


# ── SRH-009 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("SRH-009.a")
def test_changed_items_are_embedded_again(s: Searching) -> None:
    home = s.scope()
    model = embedder(s)
    todo = s.todo(home.id, "Book the boiler service")
    run_embed(s)
    model.embedded.clear()
    s.instance.todos.edit("alex", todo, "Book the chimney sweep")
    run_embed(s)
    sent = model.embedded_texts()
    assert sum("Book the chimney sweep" in t for t in sent) == 1
    assert not any("boiler" in t for t in sent)
    assert [i for i, _ in vectors(s)].count(todo) == 1


@pytest.mark.spec("SRH-009.b")
def test_a_new_model_embeds_everything_again(s: Searching) -> None:
    home = s.scope()
    first = embedder(s, "embed-a")
    for n in range(5):
        s.todo(home.id, f"Vehicle task {n}")
    run_embed(s)
    assert len(first.embedded_texts()) == 5
    second = embedder(s, "embed-b")
    (b,) = [c for c in s.instance.llm.services() if c.name == "embed-b"]
    s.instance.llm.choose_embedding("alex", b.id, "embed-b")
    # by meaning only: the words share nothing with the items
    before = s.search("insurance")
    assert before.hits == ()
    assert [r.texts for r in second.embedded] == [("insurance",)]
    run_embed(s)
    keys = {k for _, k in vectors(s)}
    assert f"{b.id}/embed-b" in keys
    assert sorted(i for i, k in vectors(s) if k == f"{b.id}/embed-b") == sorted(
        h.item_id for h in s.search("", kind="todo").hits
    )
    assert len(s.search("insurance").hits) == 5


@pytest.mark.spec("SRH-009.c")
def test_sensitive_facts_are_never_embedded(s: Searching) -> None:
    home = s.scope()
    model = embedder(s)
    s.fact(home.id, "Alarm code is 4321", sensitive=True)
    s.fact(home.id, "Alarm serviced in May")
    run_embed(s)
    sent = model.embedded_texts()
    assert any("Alarm serviced in May" in t for t in sent)
    assert not any("4321" in t for t in sent)


@pytest.mark.spec("SRH-021.a")
def test_a_slow_local_model_works_in_short_turns(
    s: Searching, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = s.scope()
    model = embedder(s)
    run_embed(s)  # whatever a new instance holds, so that only the todos are left
    model.embedded.clear()
    todos = {s.todo(home.id, f"Task {n}") for n in range(10)}
    now = [0.0]
    answer = model.embed

    def slow(request: EmbedRequest) -> EmbedAnswer:
        now[0] += 10.0 * len(request.texts)
        return answer(request)

    monkeypatch.setattr(model, "embed", slow)
    monkeypatch.setattr(s.instance.search, "monotonic", lambda: now[0])
    assert run_embed(s) == "embedded 6 items; the rest at the next run"
    first = {i for i, _ in vectors(s)} & todos
    assert len(first) == 6
    assert run_embed(s) == "embedded 4 items"
    assert todos <= {i for i, _ in vectors(s)}
    assert [len(r.texts) for r in model.embedded] == [1] * 10
    assert len(set(model.embedded_texts())) == 10


@pytest.mark.spec("SRH-021.b")
def test_a_failing_text_does_not_hold_up_the_others(
    s: Searching, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = s.scope()
    model = embedder(s)
    run_embed(s)
    first, *others = [s.todo(home.id, f"Task {n}") for n in range(3)]
    sent: list[str] = []
    answer = model.embed

    def picky(request: EmbedRequest) -> EmbedAnswer:
        sent.extend(request.texts)
        if "Task 0" in request.texts[0]:
            raise Unreachable("no answer in time")
        return answer(request)

    monkeypatch.setattr(model, "embed", picky)
    assert run_embed(s).startswith("embedded 0 items")
    run_embed(s)
    embedded = {i for i, _ in vectors(s)}
    assert set(others) <= embedded
    assert first not in embedded
    sent.clear()
    run_embed(s)
    assert [t for t in sent if "Task 0" in t] == sent != []
