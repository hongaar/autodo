"""Embedding workloads in the gateway (LLM-018, LLM-019)."""

from __future__ import annotations

import pytest

from autodo.core.llm.gateway import Embedded, GatewayError, Waiting
from autodo.llm import ActionRefused
from autodo.search import EMBED_WORKLOAD
from tests.fixtures.llm import MESSAGE_TEXTS, Rig, summary
from tests.fixtures.synthetic.camt import fake_iban


@pytest.mark.spec("LLM-018.a")
def test_embeddings_stay_local_by_default(rig: Rig) -> None:
    online = rig.model("online", summary())
    local = rig.model("local-embed")
    rig.add("online", "cloud")
    rig.add("local-embed", embedding=True)
    got = rig.llm.gateway.embed(EMBED_WORKLOAD, ["A synthetic text."], "user:alex")
    assert isinstance(got, Embedded) and got.service == "local-embed"
    assert local.embedded_texts() == ["A synthetic text."]
    assert online.embedded == [] and online.received == []
    assert rig.attempts(egress_only=True) == []


@pytest.mark.spec("LLM-018.b")
def test_only_embedding_models_embed(rig: Rig) -> None:
    rig.model("local-chat", summary())
    rig.model("local-embed")
    chat = rig.add("local-chat")
    embed = rig.add("local-embed", embedding=True)
    before = rig.llm.settings()
    with pytest.raises(ActionRefused):
        rig.llm.choose_embedding("alex", chat.id, "local-chat")
    with pytest.raises(ActionRefused):
        rig.llm.choose_model("alex", embed.id, "local-embed")
    assert rig.llm.settings() == before


@pytest.mark.spec("LLM-018.c")
def test_one_model_for_all_texts_of_a_call(rig: Rig) -> None:
    rig.model("embed-a").embedder = lambda text: [0.1] * 768
    rig.add("embed-a", embedding=True)
    got = rig.llm.gateway.embed(EMBED_WORKLOAD, list(MESSAGE_TEXTS), "user:alex")
    assert isinstance(got, Embedded) and got.model == "embed-a"
    assert len(got.vectors) == 3
    assert {len(v) for v in got.vectors} == {768}


@pytest.mark.spec("LLM-019.a")
def test_a_cloud_embedding_call_is_redacted_logged_and_costed(rig: Rig) -> None:
    cloud = rig.model("cloud-embed", tokens_in=0)
    rig.add("cloud-embed", "cloud", price_in="0.02", embedding=True)
    iban = fake_iban()
    got = rig.llm.gateway.embed(EMBED_WORKLOAD, [f"Pay to {iban} soon."], "user:alex")
    assert isinstance(got, Embedded)
    sent = cloud.embedded_texts()
    assert iban not in " ".join(sent)
    assert "[IBAN_1]" in sent[0]
    (entry,) = rig.attempts(egress_only=True)
    assert entry.workload == EMBED_WORKLOAD
    assert entry.fields == ("texts",)
    assert entry.outcome == "accepted"
    assert entry.tokens_in > 0
    assert entry.cost_micro > 0


@pytest.mark.spec("LLM-019.b")
def test_a_wrong_number_of_vectors_fails_on_that_model(rig: Rig) -> None:
    fake = rig.model("short-embed")
    fake.embedder = lambda text: [1.0, 0.0]
    rig.add("short-embed", embedding=True)
    original = fake.embed

    def two_for_three(request):  # type: ignore[no-untyped-def]
        answer = original(request)
        return type(answer)(answer.vectors[:2], answer.tokens_in, 0, answer.body)

    fake.embed = two_for_three  # type: ignore[method-assign]
    outcome = rig.llm.gateway.embed(EMBED_WORKLOAD, list(MESSAGE_TEXTS), "user:alex")
    assert isinstance(outcome, Waiting)
    (attempt,) = rig.attempts(workload=EMBED_WORKLOAD)
    assert attempt.outcome == "invalid"


def test_a_structured_call_to_an_embedding_workload_is_refused(rig: Rig) -> None:
    with pytest.raises(GatewayError):
        rig.call(EMBED_WORKLOAD, {"texts": ["x"]})
