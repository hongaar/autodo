"""The ``google_drive`` cloud storage driver (spec STO-006.a, STO-013.a, STO-015; design D2).

- Scope ``drive.file`` only: autodo sees only the files it created.
- Sign-in with the OAuth device flow: the page shows a code to enter at google.com/device, so
  nothing has to redirect back to the container.
- Files live in one vault folder, ``autodo-<vault id>`` at the top of My Drive unless a user moved
  it (STO-023). Each object is a file whose Drive name is the object name; ``put`` on an existing
  name uploads a new revision, which readers see whole or not at all.
- The vault folder and the papers folder carry an app property, so autodo finds them wherever they
  are; a move changes their parents and name (STO-022). Folders on the way to a path are looked
  up among the folders autodo made, the only ones ``drive.file`` shows, and made when missing.
- Every request goes through :class:`~autodo.adapters.net.egress.AllowlistHttp`, which refuses
  any host but the two declared ones.
"""

from __future__ import annotations

import importlib
import json
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any, cast
from urllib.parse import urlencode

from autodo.adapters.net.egress import Allowlist, AllowlistHttp
from autodo.ports.cloud import CredentialsSaver, SignedIn, SignInExpired, SignInFailed, SignInPrompt
from autodo.ports.storage import (
    PAPERS,
    Capabilities,
    FolderTaken,
    ObjectInfo,
    ObjectMissing,
    PapersEntry,
    StorageError,
    check_name,
    check_papers_path,
    listable,
)

LISTED = "nextPageToken, files(id, name, mimeType, size, modifiedTime, md5Checksum)"
DRIVER = "google_drive"
LABEL = "Google Drive"
HOSTS = ("oauth2.googleapis.com", "www.googleapis.com")
SCOPE = "https://www.googleapis.com/auth/drive.file"
DEVICE_URL = "https://oauth2.googleapis.com/device/code"
TOKEN_URL = "https://oauth2.googleapis.com/token"  # noqa: S105 - an endpoint, not a secret
VERIFY_URL = "https://www.google.com/device"
DEVICE_GRANT = "urn:ietf:params:oauth:grant-type:device_code"
FOLDER_MIME = "application/vnd.google-apps.folder"
FILE_MIME = "application/octet-stream"
VAULT_PROPERTY = "autodo_vault"
PAPERS_PROPERTY = "autodo_papers"
"""Marks the ``autodo papers`` folder of a vault, so ``drive.file`` finds it again (STO-017)."""

# The autodo project's OAuth client of type "TVs and limited input devices" (owner answer Q39 A).
# Google's own guidance: the secret of an installed-app client is not confidential. Empty until
# the project registers the client (issue #137).
BUILT_IN_CLIENT_ID = ""
BUILT_IN_CLIENT_SECRET = ""


@dataclass(frozen=True)
class Client:
    client_id: str
    client_secret: str


def built_in_client() -> Client | None:
    if not BUILT_IN_CLIENT_ID:
        return None
    return Client(BUILT_IN_CLIENT_ID, BUILT_IN_CLIENT_SECRET)


Transport = Callable[[], Any]
"""Makes an ``httplib2``-like object; production wraps a real one in the allowlist."""


def allowlisted_transport() -> Any:
    return AllowlistHttp(Allowlist(HOSTS, DRIVER))


def _post_form(http: Any, url: str, fields: dict[str, str]) -> tuple[int, dict[str, Any]]:
    response, content = http.request(
        url,
        method="POST",
        body=urlencode(fields),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        data: object = json.loads(content or b"{}")
    except ValueError:
        data = {}
    found = cast(dict[str, Any], data) if isinstance(data, dict) else {}
    return int(response.status), found


class GoogleSignIn:
    """The device flow (RFC 8628) against Google (STO-006.a, STO-015.a)."""

    def __init__(self, client: Client, transport: Transport, clock: Callable[[], float]) -> None:
        self.client = client
        self.transport = transport
        self.clock = clock
        self._http = transport()
        status, data = _post_form(
            self._http, DEVICE_URL, {"client_id": client.client_id, "scope": SCOPE}
        )
        if status != 200 or "device_code" not in data:
            raise SignInFailed("Google did not start the sign-in; try again in a minute")
        self._device_code = str(data["device_code"])
        self._interval = float(data.get("interval", 5))
        self._expires = clock() + float(data.get("expires_in", 1800))
        self._next = clock()
        self._cancelled = False
        self.prompt = SignInPrompt(
            str(data.get("verification_url") or VERIFY_URL), str(data["user_code"])
        )

    def cancel(self) -> None:
        self._cancelled = True

    def poll(self) -> SignedIn | None:
        if self._cancelled:
            raise SignInFailed("the sign-in was cancelled")
        now = self.clock()
        if now >= self._expires:
            raise SignInFailed("the code expired before it was entered; start again")
        if now < self._next:
            return None
        self._next = now + self._interval
        status, data = _post_form(
            self._http,
            TOKEN_URL,
            {
                "client_id": self.client.client_id,
                "client_secret": self.client.client_secret,
                "device_code": self._device_code,
                "grant_type": DEVICE_GRANT,
            },
        )
        error = str(data.get("error", ""))
        if error == "authorization_pending":
            return None
        if error == "slow_down":
            self._interval += 5
            return None
        if error == "access_denied":
            raise SignInFailed("the sign-in was declined in Google")
        if error == "expired_token":
            raise SignInFailed("the code expired before it was entered; start again")
        if status != 200 or "refresh_token" not in data:
            raise SignInFailed("Google refused the sign-in")
        granted = set(str(data.get("scope", "")).split())
        if granted != {SCOPE}:
            raise SignInFailed(
                "Google granted other permissions than access to autodo's own files; "
                "autodo only works with exactly that"
            )
        credentials = {
            "client_id": self.client.client_id,
            "client_secret": self.client.client_secret,
            "refresh_token": str(data["refresh_token"]),
            "access_token": str(data.get("access_token", "")),
            "scope": SCOPE,
        }
        raw = json.dumps(credentials).encode()
        account = GoogleDrive(self.transport).account(raw)
        return SignedIn(raw, account)


class GoogleDrive:
    name: str = DRIVER
    label: str = LABEL
    hosts: tuple[str, ...] = HOSTS
    papers: bool = True
    """Its folders can keep the readable copy of the papers (STO-017)."""

    def __init__(
        self,
        transport: Transport = allowlisted_transport,
        client: Client | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.transport = transport
        self.client = client
        self.clock = clock

    def folder(self, vault_id: str) -> str:
        return f"autodo-{vault_id}"

    def can_sign_in(self) -> bool:
        return (self.client or built_in_client()) is not None

    def start_sign_in(self) -> GoogleSignIn:
        client = self.client or built_in_client()
        if client is None:
            raise SignInFailed(
                "this version of autodo can't sign in to Google Drive yet; a later version will",
                "not_here",
            )
        return GoogleSignIn(client, self.transport, self.clock)

    def _service(self, raw: bytes, save: CredentialsSaver | None) -> Any:
        from google.auth.exceptions import RefreshError
        from google.oauth2.credentials import Credentials

        data = json.loads(raw)
        if data.get("scope") != SCOPE:
            raise SignInExpired("the stored Google sign-in has other permissions; sign in again")
        creds = Credentials(  # pyright: ignore[reportCallIssue]
            token=data.get("access_token") or None,
            refresh_token=data["refresh_token"],
            token_uri=TOKEN_URL,
            client_id=data["client_id"],
            client_secret=data["client_secret"],
            scopes=[SCOPE],
        )
        authorized_http: Any = _google("google_auth_httplib2").AuthorizedHttp
        authorized = _SavingHttp(authorized_http(creds, http=self.transport()), creds, data, save)
        try:
            return _google("googleapiclient.discovery").build(
                "drive", "v3", http=authorized, cache_discovery=False, static_discovery=True
            )
        except RefreshError as exc:  # pragma: no cover - build makes no request
            raise SignInExpired("the Google sign-in has expired; sign in again") from exc

    def account(self, raw: bytes) -> str:
        service = self._service(raw, None)
        about = _execute(service.about().get(fields="user(emailAddress)"))
        return str(about.get("user", {}).get("emailAddress", "your Google account"))

    def open(
        self, credentials: bytes, vault_id: str, save: CredentialsSaver, folder: str = ""
    ) -> GoogleDriveFolder:
        return GoogleDriveFolder(
            self._service(credentials, save), folder or self.folder(vault_id), vault_id
        )

    def vaults(self, credentials: bytes, save: CredentialsSaver) -> list[str]:
        """The vault folders autodo created in this account; creates nothing (SHR-001).
        With ``drive.file``, Google shows only folders this app created (owner answer Q75)."""
        service = self._service(credentials, save)
        query = f"mimeType = '{FOLDER_MIME}' and trashed = false"
        found = _execute(
            service.files().list(q=query, spaces="drive", fields="files(id, name, appProperties)")
        )
        ids = {
            str(item.get("appProperties", {}).get(VAULT_PROPERTY, ""))
            for item in found.get("files", [])
        }
        return sorted(i for i in ids if i)


class _SavingHttp:
    """An authorized transport that hands refreshed tokens to the vault (STO-015.b)."""

    def __init__(
        self, inner: Any, creds: Any, data: dict[str, Any], save: CredentialsSaver | None
    ) -> None:
        self.inner = inner
        self.creds = creds
        self.data = data
        self.save = save
        self.timeout = getattr(inner, "timeout", None)

    def request(self, *args: Any, **kwargs: Any) -> Any:
        result = self.inner.request(*args, **kwargs)
        token = self.creds.token
        if self.save is not None and token and token != self.data.get("access_token"):
            self.data["access_token"] = token
            refresh = getattr(self.creds, "refresh_token", None)
            if refresh:
                self.data["refresh_token"] = refresh
            self.save(json.dumps(self.data).encode())
        return result

    def close(self) -> None:
        close = getattr(self.inner, "close", None)
        if close is not None:
            close()


def _execute(request: Any) -> Any:
    from google.auth.exceptions import RefreshError

    http_error: type[Exception] = _google("googleapiclient.errors").HttpError

    try:
        return request.execute(num_retries=2)
    except RefreshError as exc:
        raise SignInExpired("the Google sign-in has expired; sign in again") from exc
    except http_error as exc:
        resp: Any = getattr(exc, "resp", None)
        status = int(getattr(resp, "status", 0))
        if status in (401, 403):
            raise SignInExpired(f"Google refused access ({status}); sign in again") from exc
        if status == 404:
            raise ObjectMissing("") from exc
        raise StorageError(f"Google Drive answered {status}") from exc
    except OSError as exc:
        raise StorageError(f"Google Drive could not be reached: {exc}") from exc


def _google(module: str) -> Any:
    """The Google API client ships no type information; reach it as ``Any``."""
    return importlib.import_module(module)


def _quote(text: str) -> str:
    return text.replace("\\", "\\\\").replace("'", "\\'")


class GoogleDriveFolder:
    """autodo's folder in My Drive as a storage backend (STO-001, STO-013.c)."""

    driver = DRIVER
    capabilities = Capabilities(atomic_rename=False, conditional_put=False, papers=True)

    def __init__(self, service: Any, path: str, vault_id: str) -> None:
        self.service = service
        self.path = path
        self.vault_id = vault_id
        self.papers_path = PAPERS
        self._lock = threading.RLock()
        self._ids: dict[str, str] | None = None
        self.folder_id = self._find_or_create_folder()

    def describe(self) -> str:
        return f"Google Drive, folder {self.path}"

    def _find_or_create_folder(self) -> str:
        files = self.service.files()
        query = (
            f"mimeType = '{FOLDER_MIME}' and trashed = false and "
            f"appProperties has {{ key='{VAULT_PROPERTY}' and value='{_quote(self.vault_id)}' }}"
        )
        found = _execute(files.list(q=query, spaces="drive", fields="files(id, name)"))
        for item in found.get("files", []):
            return str(item["id"])
        *parents, name = self.path.split("/")
        body = {
            "name": name,
            "mimeType": FOLDER_MIME,
            "parents": [self._make(parents)],
            "appProperties": {VAULT_PROPERTY: self.vault_id},
        }
        return str(_execute(files.create(body=body, fields="id"))["id"])

    # ── folders on a path, and moving them (STO-022, STO-023) ───────────────
    def _folder_in(self, parent: str, name: str) -> str | None:
        found = self._child(parent, name)
        if found is None or found.get("mimeType") != FOLDER_MIME:
            return None
        return str(found["id"])

    def _make(self, parts: list[str]) -> str:
        """The folder at ``parts`` from the top of My Drive, made where missing; its id."""
        folder = "root"
        for part in parts:
            found = self._folder_in(folder, part)
            if found is None:
                body = {"name": part, "mimeType": FOLDER_MIME, "parents": [folder]}
                found = str(_execute(self.service.files().create(body=body, fields="id"))["id"])
            folder = found
        return folder

    def _at(self, path: str) -> str | None:
        folder: str | None = "root"
        for part in path.split("/"):
            folder = None if folder is None else self._folder_in(folder, part)
        return folder

    def _move(self, folder: str, target: str) -> None:
        """Move the folder ``folder`` (an id) to ``target`` in one update; never onto a folder
        that is there already."""
        if self._at(target) is not None:
            raise FolderTaken(target)
        *parents, name = target.split("/")
        parent = self._make(parents)
        files = self.service.files()
        meta = cast(dict[str, Any], _execute(files.get(fileId=folder, fields="parents")))
        old = cast(list[str], meta.get("parents") or [])
        _execute(
            files.update(
                fileId=folder,
                body={"name": name},
                addParents=parent,
                removeParents=",".join(old),
                fields="id",
            )
        )

    def folder_path(self) -> str:
        return self.path

    def move_folder(self, path: str) -> None:
        with self._lock:
            self._move(self.folder_id, path)
            self.path = path

    def papers_move(self, path: str) -> None:
        with self._lock:
            found = self._papers_root(create=False)
            if found is None or path == self.papers_path:
                return
            self._move(found, path)

    def _index(self, refresh: bool = False) -> dict[str, str]:
        with self._lock:
            if self._ids is not None and not refresh:
                return self._ids
            ids: dict[str, str] = {}
            token: str | None = None
            while True:
                page = _execute(
                    self.service.files().list(
                        q=f"'{self.folder_id}' in parents and trashed = false",
                        spaces="drive",
                        fields="nextPageToken, files(id, name)",
                        pageSize=1000,
                        pageToken=token,
                    )
                )
                for item in page.get("files", []):
                    ids.setdefault(str(item["name"]), str(item["id"]))
                token = page.get("nextPageToken")
                if not token:
                    break
            self._ids = ids
            return ids

    def _id(self, name: str) -> str | None:
        check_name(name)  # before any request (STO-013.c)
        return self._index().get(name)

    def get(self, name: str) -> bytes:
        file_id = self._id(name)
        if file_id is None:
            raise ObjectMissing(name)
        try:
            return bytes(_execute(self.service.files().get_media(fileId=file_id)))
        except ObjectMissing:
            raise ObjectMissing(name) from None

    def put(self, name: str, data: bytes) -> None:
        check_name(name)
        upload: Any = _google("googleapiclient.http").MediaInMemoryUpload
        media = upload(data, mimetype=FILE_MIME, resumable=False)
        with self._lock:
            file_id = self._id(name)
            files = self.service.files()
            if file_id is not None:
                _execute(files.update(fileId=file_id, media_body=media, fields="id"))
                return
            created = _execute(
                files.create(
                    body={"name": name, "parents": [self.folder_id], "mimeType": FILE_MIME},
                    media_body=media,
                    fields="id",
                )
            )
            self._index()[name] = str(created["id"])

    def list(self, prefix: str = "") -> list[str]:
        return sorted(n for n in self._index(refresh=True) if n.startswith(prefix))

    def delete(self, name: str) -> None:
        with self._lock:
            file_id = self._id(name)
            if file_id is None:
                raise ObjectMissing(name)
            _execute(self.service.files().delete(fileId=file_id))
            self._index().pop(name, None)

    def stat(self, name: str) -> ObjectInfo | None:
        file_id = self._id(name)
        if file_id is None:
            return None
        try:
            meta = _execute(self.service.files().get(fileId=file_id, fields="size, modifiedTime"))
        except ObjectMissing:
            return None
        modified = str(meta.get("modifiedTime", "1970-01-01T00:00:00Z")).replace("Z", "+00:00")
        return ObjectInfo(name, int(meta.get("size", 0)), datetime.fromisoformat(modified))

    # ── the readable copy of the papers (STO-017) ───────────────────────────
    def papers_location(self) -> str:
        return f"{self.papers_path} in Google Drive"

    def _papers_root(self, create: bool) -> str | None:
        files = self.service.files()
        query = (
            f"mimeType = '{FOLDER_MIME}' and trashed = false and "
            f"appProperties has {{ key='{PAPERS_PROPERTY}' and value='{_quote(self.vault_id)}' }}"
        )
        found = _execute(files.list(q=query, spaces="drive", fields="files(id, name)"))
        for item in found.get("files", []):
            return str(item["id"])
        if not create:
            return None
        *parents, name = self.papers_path.split("/")
        body = {
            "name": name,
            "mimeType": FOLDER_MIME,
            "parents": [self._make(parents)],
            "appProperties": {PAPERS_PROPERTY: self.vault_id},
        }
        return str(_execute(files.create(body=body, fields="id"))["id"])

    def _child(self, parent: str, name: str) -> dict[str, Any] | None:
        page = _execute(
            self.service.files().list(
                q=f"'{parent}' in parents and trashed = false",
                spaces="drive",
                fields="files(id, name, mimeType)",
                pageSize=1000,
            )
        )
        for item in page.get("files", []):
            if item.get("name") == name:
                return cast(dict[str, Any], item)
        return None

    def _papers_folder(self, parts: list[str], create: bool) -> str | None:
        folder = self._papers_root(create)
        for part in parts:
            if folder is None:
                return None
            found = self._child(folder, part)
            if found is not None:
                folder = str(found["id"])
            elif create:
                body = {"name": part, "mimeType": FOLDER_MIME, "parents": [folder]}
                folder = str(_execute(self.service.files().create(body=body, fields="id"))["id"])
            else:
                return None
        return folder

    def _papers_file(self, path: str) -> dict[str, Any] | None:
        *parts, name = check_papers_path(path).split("/")
        folder = self._papers_folder(parts, create=False)
        found = None if folder is None else self._child(folder, name)
        if found is None or found.get("mimeType") == FOLDER_MIME:
            return None
        return found

    def papers_put(self, path: str, data: bytes) -> str:
        *parts, name = check_papers_path(path).split("/")
        upload: Any = _google("googleapiclient.http").MediaInMemoryUpload
        media = upload(data, mimetype=FILE_MIME, resumable=False)
        with self._lock:
            folder = self._papers_folder(parts, create=True)
            if folder is None:
                raise StorageError("the papers folder could not be made")
            found = self._child(folder, name)
            files = self.service.files()
            if found is not None:
                _execute(files.update(fileId=str(found["id"]), media_body=media, fields="id"))
            else:
                body = {"name": name, "parents": [folder], "mimeType": FILE_MIME}
                _execute(files.create(body=body, media_body=media, fields="id"))
        return self.papers_fingerprint(path) or ""

    def papers_remove(self, path: str) -> None:
        with self._lock:
            found = self._papers_file(path)
            if found is not None:
                _execute(self.service.files().delete(fileId=str(found["id"])))

    def papers_list(self) -> list[PapersEntry]:
        """The files under the papers folder that ``drive.file`` shows: the ones autodo made,
        wherever they were moved among the folders it can see (STO-025)."""
        root = self._papers_root(create=False)
        if root is None:
            return []
        found: list[PapersEntry] = []
        folders = [(root, "")]
        while folders:
            folder, at = folders.pop()
            for item in self._children(folder):
                name = f"{at}{item.get('name', '')}"
                if item.get("mimeType") == FOLDER_MIME:
                    folders.append((str(item["id"]), f"{name}/"))
                elif listable(name):
                    size = str(item.get("size", ""))
                    fingerprint = ":".join(
                        str(item.get(k, "")) for k in ("size", "modifiedTime", "md5Checksum")
                    )
                    found.append(PapersEntry(name, int(size or 0), fingerprint, str(item["id"])))
        return sorted(found, key=lambda e: e.path)

    def _children(self, folder: str) -> list[dict[str, Any]]:
        found: list[dict[str, Any]] = []
        token: str | None = None
        while True:
            page = _execute(
                self.service.files().list(
                    q=f"'{folder}' in parents and trashed = false",
                    spaces="drive",
                    fields=LISTED,
                    pageSize=1000,
                    pageToken=token,
                )
            )
            found += [cast(dict[str, Any], f) for f in page.get("files", [])]
            token = page.get("nextPageToken")
            if not token:
                return found

    def papers_get(self, path: str) -> bytes:
        found = self._papers_file(path)
        if found is None:
            raise ObjectMissing(path)
        return bytes(_execute(self.service.files().get_media(fileId=str(found["id"]))))

    def papers_fingerprint(self, path: str) -> str | None:
        found = self._papers_file(path)
        if found is None:
            return None
        try:
            meta = _execute(
                self.service.files().get(
                    fileId=str(found["id"]), fields="size, modifiedTime, md5Checksum"
                )
            )
        except ObjectMissing:
            return None
        return ":".join(str(meta.get(k, "")) for k in ("size", "modifiedTime", "md5Checksum"))
