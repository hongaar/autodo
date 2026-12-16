"""An in-memory stand-in for Google's OAuth device flow and Drive API v3 (synthetic, no network).

It answers the requests the ``google_drive`` driver makes through an ``httplib2``-like
``request()``. Accounts and tokens are synthetic (example.com).
"""

from __future__ import annotations

import hashlib
import itertools
import json
import re
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httplib2

SCOPE = "https://www.googleapis.com/auth/drive.file"


@dataclass
class DriveFile:
    id: str
    name: str
    mime: str
    parents: list[str]
    content: bytes = b""
    app_properties: dict[str, str] = field(default_factory=dict[str, str])
    revisions: int = 1
    by_app: bool = True
    """Made by autodo; ``drive.file`` shows autodo no other file (STO-025)."""


class FakeGoogle:
    def __init__(self, account: str = "alex@example.com") -> None:
        self.account = account
        self.files: dict[str, DriveFile] = {}
        self.lock = threading.Lock()
        self.ids = (f"f{n:06d}" for n in itertools.count(1))
        self.pending_polls = 1
        self.granted_scope = SCOPE
        self.deny = False
        self.requests: list[tuple[str, str]] = []
        self.device_requests: list[dict[str, list[str]]] = []
        self.refresh_token = "1//synthetic-refresh"  # noqa: S105 - synthetic
        self.access_token = "ya29.synthetic-access"  # noqa: S105 - synthetic
        self.fail_upload: Callable[[str], bool] = lambda name: False

    # ── helpers for tests ───────────────────────────────────────────────────
    def names_in(self, folder_id: str) -> list[str]:
        return sorted(f.name for f in self.files.values() if folder_id in f.parents)

    def folder(self, vault_id: str) -> DriveFile | None:
        for f in self.files.values():
            if f.app_properties.get("autodo_vault") == vault_id:
                return f
        return None

    def content(self, vault_id: str) -> dict[str, bytes]:
        found = self.folder(vault_id)
        assert found is not None
        return {f.name: f.content for f in self.files.values() if found.id in f.parents}

    def drop(self, vault_id: str, name: str, content: bytes) -> None:
        """Put a file in the vault folder as a user would, in the Drive app."""
        found = self.folder(vault_id)
        assert found is not None
        made = DriveFile(next(self.ids), name, "application/octet-stream", [found.id], content)
        self.files[made.id] = made

    def put_foreign(self, parent: str, name: str, content: bytes) -> DriveFile:
        """A file another app or the user made, which ``drive.file`` hides from autodo."""
        made = DriveFile(next(self.ids), name, "application/pdf", [parent], content, by_app=False)
        self.files[made.id] = made
        return made

    def path_of(self, file_id: str) -> list[str]:
        """A file's names from the top of My Drive."""
        names: list[str] = []
        found = self.files.get(file_id)
        while found is not None:
            names.insert(0, found.name)
            found = self.files.get(found.parents[0]) if found.parents else None
        return names

    def http(self) -> FakeHttp:
        return FakeHttp(self)


def _response(status: int, body: object = b"") -> tuple[httplib2.Response, bytes]:
    data = body if isinstance(body, bytes) else json.dumps(body).encode()
    return httplib2.Response({"status": str(status), "content-type": "application/json"}), data


class FakeHttp:
    timeout = None
    redirect_codes = frozenset[int]()

    def __init__(self, google: FakeGoogle) -> None:
        self.google = google

    def close(self) -> None:
        pass

    def request(
        self,
        uri: str,
        method: str = "GET",
        body: Any = None,
        headers: Any = None,
        redirections: int = 5,
        connection_type: Any = None,
    ) -> tuple[httplib2.Response, bytes]:
        g = self.google
        parts = urlsplit(uri)
        g.requests.append((method, f"{parts.hostname}{parts.path}"))
        query = parse_qs(parts.query)
        raw = body.encode() if isinstance(body, str) else (body or b"")
        with g.lock:
            if parts.hostname == "oauth2.googleapis.com":
                return self._oauth(parts.path, parse_qs(raw.decode()))
            assert parts.hostname == "www.googleapis.com", uri
            auth = (headers or {}).get("authorization", (headers or {}).get("Authorization", ""))
            if auth != f"Bearer {g.access_token}":
                return _response(401, {"error": {"code": 401}})
            return self._drive(method, parts.path, query, raw, headers or {})

    def _oauth(self, path: str, form: dict[str, list[str]]) -> tuple[httplib2.Response, bytes]:
        g = self.google
        if path == "/device/code":
            g.device_requests.append(form)
            return _response(
                200,
                {
                    "device_code": "synthetic-device",
                    "user_code": "ABCD-EFGH",
                    "verification_url": "https://www.google.com/device",
                    "expires_in": 1800,
                    "interval": 0,
                },
            )
        assert path == "/token"
        grant = form.get("grant_type", [""])[0]
        if grant == "refresh_token":
            if form.get("refresh_token", [""])[0] != g.refresh_token:
                return _response(400, {"error": "invalid_grant"})
            return _response(200, {"access_token": g.access_token, "expires_in": 3600})
        if g.deny:
            return _response(428, {"error": "access_denied"})
        if g.pending_polls > 0:
            g.pending_polls -= 1
            return _response(428, {"error": "authorization_pending"})
        return _response(
            200,
            {
                "access_token": g.access_token,
                "refresh_token": g.refresh_token,
                "expires_in": 3600,
                "scope": g.granted_scope,
                "token_type": "Bearer",
            },
        )

    def _drive(
        self, method: str, path: str, query: dict[str, list[str]], raw: bytes, headers: Any
    ) -> tuple[httplib2.Response, bytes]:
        g = self.google
        if path == "/drive/v3/about":
            return _response(200, {"user": {"emailAddress": g.account}})
        if path == "/drive/v3/files" and method == "GET":
            return _response(200, {"files": self._list(query.get("q", [""])[0])})
        if path == "/drive/v3/files" and method == "POST":
            meta = json.loads(raw or b"{}")
            return _response(200, {"id": self._create(meta, b"").id})
        if path == "/upload/drive/v3/files" and method == "POST":
            meta, content = _multipart(raw, headers)
            if g.fail_upload(meta.get("name", "")):
                return _response(500, {"error": {"code": 500}})
            return _response(200, {"id": self._create(meta, content).id})
        match = re.fullmatch(r"/(upload/)?drive/v3/files/([^/]+)", path)
        assert match is not None, path
        found = g.files.get(match[2])
        if found is None or not found.by_app:
            return _response(404, {"error": {"code": 404}})
        if method == "DELETE":
            del g.files[found.id]
            return _response(204)
        if method == "PATCH" and not match[1]:
            # a metadata update: a new name, and a move with addParents and removeParents
            found.name = str(json.loads(raw or b"{}").get("name", found.name))
            gone = ",".join(query.get("removeParents", [])).split(",")
            found.parents = [p for p in found.parents if p not in gone]
            found.parents += [p for p in query.get("addParents", []) if p]
            return _response(200, {"id": found.id})
        if method == "PATCH":
            if g.fail_upload(found.name):
                return _response(500, {"error": {"code": 500}})
            content = raw
            if "multipart" in str(headers.get("content-type", "")):
                _, content = _multipart(raw, headers)
            found.content = bytes(content)
            found.revisions += 1
            return _response(200, {"id": found.id})
        if query.get("alt") == ["media"]:
            return _response(200, found.content)
        return _response(
            200,
            {
                "parents": list(found.parents),
                "size": str(len(found.content)),
                "modifiedTime": "2026-12-07T12:00:00.000Z",
                "md5Checksum": hashlib.md5(found.content).hexdigest(),  # noqa: S324 - as Drive does
            },
        )

    def _create(self, meta: dict[str, Any], content: bytes) -> DriveFile:
        g = self.google
        created = DriveFile(
            id=next(g.ids),
            name=str(meta.get("name", "")),
            mime=str(meta.get("mimeType", "application/octet-stream")),
            parents=list(meta.get("parents") or ["root"]),
            content=content,
            app_properties=dict(meta.get("appProperties", {})),
        )
        g.files[created.id] = created
        return created

    def _list(self, q: str) -> list[dict[str, Any]]:
        g = self.google
        props = re.search(r"key='([^']+)' and value='([^']+)'", q)
        named = re.search(r"name contains '([^']+)'", q)
        if named is not None:
            hits = [
                f
                for f in g.files.values()
                if named[1] in f.name and f.mime == "application/vnd.google-apps.folder"
            ]
            return [
                {"id": f.id, "name": f.name, "appProperties": dict(f.app_properties)} for f in hits
            ]
        if props is not None:
            key, value = props[1], props[2]
            hits = [f for f in g.files.values() if f.app_properties.get(key) == value]
        else:
            parent = re.search(r"'([^']+)' in parents", q)
            if parent is None:
                # every folder autodo made: drive.file shows no others
                folders = [f for f in g.files.values() if f.mime.endswith(".folder")]
                return [
                    {"id": f.id, "name": f.name, "appProperties": dict(f.app_properties)}
                    for f in folders
                ]
            hits = [f for f in g.files.values() if parent[1] in f.parents]
        return [
            {
                "id": f.id,
                "name": f.name,
                "mimeType": f.mime,
                "size": str(len(f.content)),
                "modifiedTime": "2026-12-07T12:00:00.000Z",
                "md5Checksum": hashlib.md5(f.content).hexdigest(),  # noqa: S324 - as Drive does
            }
            for f in hits
            if f.by_app
        ]


def _multipart(raw: bytes, headers: Any) -> tuple[dict[str, Any], bytes]:
    """The metadata and the media of a ``multipart/related`` upload, byte for byte.

    Split on the boundary by hand: the ``email`` parser folds a trailing ``\r`` of a binary
    body into the line break before the next boundary, so 1 upload in 256 lost its last byte.
    """
    content_type = headers.get("content-type", headers.get("Content-Type", ""))
    found = re.search(r'boundary="?([^";]+)"?', content_type)
    assert found is not None, content_type
    delimiter = b"--" + found[1].encode()
    parts: list[bytes] = []
    for section in raw.split(delimiter)[1:-1]:
        newline = b"\r\n" if section.startswith(b"\r\n") else b"\n"
        _, body = section[len(newline) :].split(newline + newline, 1)
        assert body.endswith(newline), "a part ends with a line break before the boundary"
        parts.append(body[: -len(newline)])
    return json.loads(parts[0]), parts[1]
