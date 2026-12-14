"""Answers from recorded cassettes; never opens a connection on its own (LLM-011.a).

Recording needs ``AUTODO_LLM_RECORD=1`` and a real provider to wrap (design D9). Only synthetic
inputs may be recorded; the cassettes live in ``tests/fixtures/synthetic/llm/cassettes``.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

from autodo.adapters.llm.fake import embed_body, request_body
from autodo.ports.llm import (
    EmbedAnswer,
    EmbedRequest,
    HostRefused,
    LlmProvider,
    ModelAnswer,
    ModelRequest,
    NoCassette,
    ProviderError,
    ProviderFailure,
    Unreachable,
)

RECORD_ENV = "AUTODO_LLM_RECORD"
ERRORS: dict[str, type[ProviderFailure]] = {
    "unreachable": Unreachable,
    "host_refused": HostRefused,
    "provider_error": ProviderError,
}


def cassette_key(kind: str, model: str, request: ModelRequest) -> str:
    canonical = json.dumps(
        {
            "kind": kind,
            "model": model,
            "workload": request.workload,
            "instructions": request.instructions,
            "input": request.input_json,
            "schema": request.output_schema,
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode()).hexdigest()


class ReplayProvider:
    def __init__(
        self, cassettes: Path, kind: str, model: str, record: LlmProvider | None = None
    ) -> None:
        self.cassettes = cassettes
        self.kind = kind
        self.model = model
        self.record = record

    def path(self, request: ModelRequest) -> Path:
        return self.cassettes / f"{cassette_key(self.kind, self.model, request)}.json"

    def complete(self, request: ModelRequest) -> ModelAnswer:
        path = self.path(request)
        body = request_body(request)
        if path.exists():
            data: dict[str, Any] = json.loads(path.read_text())
            if "error" in data:
                raise ERRORS[data["error"]](str(data.get("message", data["error"])), body)
            answer = data["answer"]
            return ModelAnswer(
                str(answer["text"]),
                int(answer["tokens_in"]),
                int(answer["tokens_out"]),
                0,
                body,
                truncated=bool(answer.get("truncated", False)),
            )
        if self.record is not None and os.environ.get(RECORD_ENV) == "1":
            got = self.record.complete(request)
            self.save(
                request,
                {
                    "text": got.text,
                    "tokens_in": got.tokens_in,
                    "tokens_out": got.tokens_out,
                    "truncated": got.truncated,
                },
            )
            return got
        raise NoCassette(f"no cassette for request {path.stem}", body)

    def embed_path(self, request: EmbedRequest) -> Path:
        canonical = json.dumps(
            {
                "kind": self.kind,
                "model": self.model,
                "workload": request.workload,
                "texts": list(request.texts),
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        return self.cassettes / f"{hashlib.sha256(canonical.encode()).hexdigest()}.json"

    def embed(self, request: EmbedRequest) -> EmbedAnswer:
        path = self.embed_path(request)
        body = embed_body(request)
        if path.exists():
            data: dict[str, Any] = json.loads(path.read_text())
            if "error" in data:
                raise ERRORS[data["error"]](str(data.get("message", data["error"])), body)
            answer = data["answer"]
            vectors = tuple(tuple(float(x) for x in v) for v in answer["vectors"])
            return EmbedAnswer(vectors, int(answer["tokens_in"]), 0, body)
        if self.record is not None and os.environ.get(RECORD_ENV) == "1":
            got = self.record.embed(request)
            self.cassettes.mkdir(parents=True, exist_ok=True)
            record = {
                "kind": self.kind,
                "model": self.model,
                "request": {"workload": request.workload, "texts": list(request.texts)},
                "answer": {"vectors": [list(v) for v in got.vectors], "tokens_in": got.tokens_in},
            }
            path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
            return got
        raise NoCassette(f"no cassette for request {path.stem}", body)

    def save(self, request: ModelRequest, answer: dict[str, Any]) -> None:
        self.cassettes.mkdir(parents=True, exist_ok=True)
        record = {
            "kind": self.kind,
            "model": self.model,
            "request": {
                "workload": request.workload,
                "instructions": request.instructions,
                "input": request.input_json,
                "schema": request.output_schema,
            },
            "answer": answer,
        }
        self.path(request).write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
