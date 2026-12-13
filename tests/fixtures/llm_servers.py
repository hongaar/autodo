"""Loopback servers that speak just enough of the OpenAI and Anthropic APIs (LLM-010)."""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


@dataclass
class Reply:
    status: int = 200
    body: Any = None
    headers: dict[str, str] = field(default_factory=dict[str, str])
    raw: bytes | None = None


@dataclass
class Received:
    path: str
    headers: dict[str, str]
    body: bytes
    method: str = "POST"

    @property
    def json(self) -> Any:
        return json.loads(self.body)


def openai_reply(content: str, tokens_in: int = 12, tokens_out: int = 7) -> Reply:
    return Reply(
        body={
            "id": "chatcmpl-test",
            "object": "chat.completion",
            "created": 0,
            "model": "test-model",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": tokens_in,
                "completion_tokens": tokens_out,
                "total_tokens": tokens_in + tokens_out,
            },
        }
    )


def embeddings_reply(*vectors: list[float], tokens_in: int = 9) -> Reply:
    """An OpenAI embeddings answer (LLM-019)."""
    return Reply(
        body={
            "object": "list",
            "model": "test-embed",
            "data": [
                {"object": "embedding", "index": i, "embedding": v} for i, v in enumerate(vectors)
            ],
            "usage": {"prompt_tokens": tokens_in, "total_tokens": tokens_in},
        }
    )


def anthropic_reply(
    answer: Any = None, text: str | None = None, tokens_in: int = 12, tokens_out: int = 7
) -> Reply:
    block: dict[str, Any] = (
        {"type": "text", "text": text}
        if text is not None
        else {"type": "tool_use", "id": "toolu_test", "name": "answer", "input": answer}
    )
    return Reply(
        body={
            "id": "msg_test",
            "type": "message",
            "role": "assistant",
            "model": "test-model",
            "content": [block],
            "stop_reason": "tool_use" if text is None else "end_turn",
            "stop_sequence": None,
            "usage": {"input_tokens": tokens_in, "output_tokens": tokens_out},
        }
    )


@dataclass
class ApiServer:
    replies: list[Reply] = field(default_factory=list[Reply])
    received: list[Received] = field(default_factory=list[Received])
    port: int = 0
    gets: dict[str, Reply] = field(default_factory=dict[str, Reply])
    """Answers to GET requests by path, such as a model list (CON-016)."""

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def reply(self, request: Received) -> Reply:
        self.received.append(request)
        if not self.replies:
            return Reply(500, {"error": "no reply scripted"})
        return self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]


@contextmanager
def api_server(*replies: Reply) -> Iterator[ApiServer]:
    server = ApiServer(list(replies))

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            length = int(self.headers.get("content-length", "0"))
            body = self.rfile.read(length)
            reply = server.reply(
                Received(self.path, {k.lower(): v for k, v in self.headers.items()}, body)
            )
            data = reply.raw if reply.raw is not None else json.dumps(reply.body).encode()
            self.send_response(reply.status)
            for name, value in reply.headers.items():
                self.send_header(name, value)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            path = self.path.split("?")[0]
            request = Received(path, {k.lower(): v for k, v in self.headers.items()}, b"", "GET")
            server.received.append(request)
            reply = server.gets.get(path, Reply(404, {"error": "not found"}))
            data = reply.raw if reply.raw is not None else json.dumps(reply.body).encode()
            self.send_response(reply.status)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format: str, *args: Any) -> None:
            del format, args

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.port = int(httpd.server_address[1])
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        httpd.shutdown()
        httpd.server_close()


def models_reply(*ids: str) -> Reply:
    """A ``GET /v1/models`` answer, as OpenAI-compatible servers and Anthropic give it."""
    return Reply(body={"object": "list", "data": [{"id": i, "object": "model"} for i in ids]})
