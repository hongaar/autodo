"""The ``proton_drive`` cloud storage driver (spec STO-006.b, STO-013.b, STO-014; design D3, D4).

It runs the official Proton Drive CLI, one call at a time:
- The CLI keeps its session as ``auth-session.json`` in ``PROTON_DRIVE_CACHE_DIR`` when
  ``PROTON_DRIVE_CREDENTIALS_STORE=unsafe_file``. For each call autodo makes a fresh folder on
  ``/dev/shm`` (memory only, mode 0700), writes the session from the vault into it, runs the CLI,
  reads the possibly refreshed session back for the vault, and removes the folder (STO-014.a).
- Its traffic goes through :class:`~autodo.adapters.net.egress.ConnectProxy`, which tunnels only
  to Proton's declared hosts: the API and its block-storage hosts (STO-013.b, STO-013.d). A failed
  call names a refused host and never shows the CLI's stack trace (STO-013.e).
- Files live flat in the vault folder, ``/my-files/autodo/<vault id>`` unless a user moved it
  (STO-023): an object name's ``/`` is stored as ``~``. The papers folder is at the path a user
  chose from the top of the drive (STO-017, STO-022); both move with the CLI's ``move``, plus a
  ``rename`` when the name changes: the pinned CLI's ``move`` keeps a node's name.
- The file inbox (STO-016) is a real folder ``inbox`` next to them, created on connect. Users drop
  files there under any name and in subfolders; autodo lists, downloads and moves them (to
  ``inbox/archive``, INB-007), and never uploads to or deletes from it.
"""

from __future__ import annotations

import contextlib
import json
import logging
import os
import re
import shutil
import signal
import subprocess
import tempfile
import threading
from collections.abc import Callable, Generator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import IO, Any, NoReturn, cast

from autodo.adapters.net.egress import Allowlist, ConnectProxy
from autodo.core import redaction
from autodo.ports.cloud import (
    CredentialsSaver,
    SignedIn,
    SignInExpired,
    SignInFailed,
    SignInPrompt,
)
from autodo.ports.storage import (
    INBOX,
    INBOX_FOLDER,
    PAPERS,
    Capabilities,
    FolderTaken,
    InboxEntry,
    ObjectInfo,
    ObjectMissing,
    PapersEntry,
    StorageError,
    check_inbox_path,
    check_name,
    check_papers_path,
    listable,
)

DRIVER = "proton_drive"
LABEL = "Proton Drive"
API_HOST = "drive-api.proton.me"
BLOCK_HOSTS: tuple[str, ...] = ("fra-storage.proton.me", "zrh-storage.proton.me")
"""Proton's block storage hosts, which the API hands out per upload and download (STO-013.d). An
exact list (owner's decision): another region stays refused, and the failing call names it
(STO-013.e), until a reviewed change adds it."""
HOSTS = (API_HOST, *BLOCK_HOSTS)
EXECUTABLE = "proton-drive"
ROOT = "/my-files"
_VAULT = re.compile(r"^[0-9a-z]{8,64}$")
PARENT = "autodo"
log = logging.getLogger(__name__)
SESSION_FILES = ("auth-session.json", "clientUid.json", "config.json", "events.json")
SHM = Path("/dev/shm")  # noqa: S108 - memory-backed by design (STO-014.a)
TIMEOUT = 600
SEP = "~"
_SAID = 300
"""How much of what the CLI printed goes in the log."""
CANNOT_RUN_HINTS = ("avx", "illegal instruction", "exec format error")
"""What the CLI, a Bun build, prints when it can't run on this processor (STO-026.b)."""
EXPIRED_HINTS = ("not logged in", "login required", "unauthorized", "session expired", "401")


def flat(name: str) -> str:
    return check_name(name).replace("/", SEP)


def unflat(stored: str) -> str:
    return stored.replace(SEP, "/")


Runner = Callable[..., "subprocess.CompletedProcess[str]"]


def failure(done: subprocess.CompletedProcess[str], undeclared: list[str]) -> StorageError:
    """A short, readable error for a failed CLI call, never its stack trace (STO-013.e)."""
    if undeclared:
        hosts = ", ".join(dict.fromkeys(undeclared))
        return StorageError(
            f"Proton Drive needs a storage server autodo doesn't allow yet ({hosts})"
        )
    output = done.stderr if done.stderr.strip() else done.stdout
    if any(h in output.lower() for h in EXPIRED_HINTS):
        return SignInExpired("the Proton Drive sign-in has expired; sign in again")
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    last = redaction.redact(lines[-1][:300]) if lines else ""
    return StorageError(f"the Proton Drive CLI failed: {last or done.returncode}")


class ProtonCli:
    """Runs the CLI with a sealed session, behind the egress proxy (STO-013.b, STO-014)."""

    def __init__(
        self,
        executable: str = EXECUTABLE,
        hosts: tuple[str, ...] = HOSTS,
        shm: Path = SHM,
        proxy_connect: Callable[[str, int], Any] | None = None,
    ) -> None:
        self.executable = executable
        self.allowlist = Allowlist(hosts, DRIVER)
        self.shm = shm
        self.proxy_connect = proxy_connect
        self._lock = threading.Lock()

    @contextmanager
    def workspace(self, session: dict[str, str] | None) -> Generator[Path]:
        base = self.shm if self.shm.is_dir() else None
        folder = Path(tempfile.mkdtemp(prefix="autodo-proton-", dir=base))
        try:
            folder.chmod(0o700)
            for name, text in (session or {}).items():
                if name in SESSION_FILES:
                    path = folder / name
                    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                    with os.fdopen(fd, "w", encoding="utf-8") as handle:
                        handle.write(text)
            yield folder
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    def environment(self, folder: Path, proxy: str) -> dict[str, str]:
        return {
            "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
            "HOME": str(folder),
            "PROTON_DRIVE_CREDENTIALS_STORE": "unsafe_file",
            "PROTON_DRIVE_CACHE_DIR": str(folder),
            "PROTON_DRIVE_LOG_LEVEL": "ERROR",
            "HTTPS_PROXY": proxy,
            "HTTP_PROXY": proxy,
            "https_proxy": proxy,
            "http_proxy": proxy,
            "NO_PROXY": "",
            "no_proxy": "",
        }

    @staticmethod
    def read_session(folder: Path) -> dict[str, str]:
        found: dict[str, str] = {}
        for name in SESSION_FILES:
            path = folder / name
            if path.is_file():
                found[name] = path.read_text(encoding="utf-8")
        return found

    def run(
        self, args: list[str], session: dict[str, str], files: dict[str, bytes] | None = None
    ) -> tuple[str, dict[str, str], dict[str, bytes]]:
        """Run one command; returns its stdout, the session after it, and the files in the
        ``transfer`` folder afterwards. ``files`` are written there first; the folder's path
        replaces ``{transfer}`` in ``args``."""
        with self._lock, self.workspace(session) as folder, self.proxy() as proxy:
            transfer = folder / "transfer"
            transfer.mkdir(mode=0o700)
            for name, data in (files or {}).items():
                (transfer / name).write_bytes(data)
            argv = [self.executable, *(a.replace("{transfer}", str(transfer)) for a in args)]
            try:
                done = subprocess.run(
                    [*argv, "--json"],
                    cwd=folder,
                    env=self.environment(folder, proxy.url),
                    capture_output=True,
                    text=True,
                    timeout=TIMEOUT,
                    check=False,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                raise StorageError(f"the Proton Drive CLI did not run: {exc}") from None
            refreshed = self.read_session(folder) or session
            if done.returncode != 0:
                raise failure(done, proxy.undeclared)
            after = {p.name: p.read_bytes() for p in transfer.iterdir() if p.is_file()}
            return done.stdout, refreshed, after

    @contextmanager
    def proxy(self) -> Generator[ConnectProxy]:
        with ConnectProxy(self.allowlist, self.proxy_connect) as proxy:
            yield proxy


def _cannot_run(code: int | None, said: str) -> bool:
    if code == -signal.SIGILL:
        return True
    lowered = said.lower()
    return any(hint in lowered for hint in CANNOT_RUN_HINTS)


class ProtonSignIn:
    """``auth login`` runs while the page shows the URL it prints (STO-006.b)."""

    def __init__(self, cli: ProtonCli) -> None:
        self.cli = cli
        self._workspace = cli.workspace(None)
        self._folder = self._workspace.__enter__()
        self._proxy = cli.proxy()
        proxy = self._proxy.__enter__()
        try:
            self._process = subprocess.Popen(
                [cli.executable, "auth", "login", "--json"],
                cwd=self._folder,
                env=cli.environment(self._folder, proxy.url),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
        except OSError as exc:
            self._close()
            raise SignInFailed(f"the Proton Drive CLI did not start: {exc}", "not_here") from None
        url = self._read_url()
        if url is None:
            self._quit_early()
        self.prompt = SignInPrompt(url)

    def _quit_early(self) -> NoReturn:
        """The CLI ended or went quiet before its sign-in link: say why, if it can't run here
        (STO-026.b)."""
        try:
            code = self._process.wait(timeout=5)
            said = redaction.redact(cast(IO[str], self._process.stderr).read()[-_SAID:].strip())
        except subprocess.TimeoutExpired:
            code, said = None, ""
        self.cancel()
        log.warning("the Proton Drive CLI gave no sign-in link (exit %s): %s", code, said or "-")
        if _cannot_run(code, said):
            raise SignInFailed("the Proton Drive CLI can't run on this computer", "not_here")
        raise SignInFailed("Proton Drive did not start the sign-in; try again")

    def _read_url(self) -> str | None:
        stdout = cast(IO[str], self._process.stdout)
        for _ in range(50):
            line = stdout.readline()
            if not line:
                return None
            try:
                data: object = json.loads(line)
            except ValueError:
                continue
            if isinstance(data, dict):
                url = str(cast(dict[str, object], data).get("signInUrl", ""))
                if url.startswith("https://"):
                    return url
        return None

    def poll(self) -> SignedIn | None:
        code = self._process.poll()
        if code is None:
            return None
        try:
            if code != 0:
                raise SignInFailed("Proton Drive refused the sign-in")
            session = ProtonCli.read_session(self._folder)
            if "auth-session.json" not in session:
                raise SignInFailed("Proton Drive finished without a session")
            return SignedIn(json.dumps(session).encode(), "your Proton account")
        finally:
            self._close()

    def cancel(self) -> None:
        if self._process.poll() is None:
            self._process.kill()
            self._process.wait(timeout=5)
        self._close()

    def _close(self) -> None:
        try:
            self._proxy.__exit__(None, None, None)
        finally:
            self._workspace.__exit__(None, None, None)


class ProtonDrive:
    name: str = DRIVER
    label: str = LABEL
    hosts: tuple[str, ...] = HOSTS
    papers: bool = True
    """Its folders can keep the readable copy of the papers (STO-017)."""

    def __init__(self, cli: ProtonCli | None = None) -> None:
        self.cli = cli or ProtonCli()

    def folder(self, vault_id: str) -> str:
        return f"{PARENT}/{vault_id}"

    def inbox_folder(self, papers: str) -> str:
        """The inbox folder in a papers folder, as the user sees it in Proton Drive
        (STO-016)."""
        return f"/{papers}/{INBOX_FOLDER}"

    def can_sign_in(self) -> bool:
        return shutil.which(self.cli.executable) is not None or Path(self.cli.executable).is_file()

    def start_sign_in(self) -> ProtonSignIn:
        if not self.can_sign_in():
            raise SignInFailed("the Proton Drive CLI is not installed in this image", "not_here")
        return ProtonSignIn(self.cli)

    def open(
        self, credentials: bytes, vault_id: str, save: CredentialsSaver, folder: str = ""
    ) -> ProtonDriveFolder:
        session = cast(dict[str, str], json.loads(credentials))
        return ProtonDriveFolder(
            self.cli, session, save, f"{ROOT}/{folder or self.folder(vault_id)}"
        )

    def open_at(
        self, credentials: bytes, path: str, save: CredentialsSaver
    ) -> ProtonDriveFolder | None:
        """The folder at ``path`` if it exists; creates nothing (STO-024)."""
        session = cast(dict[str, str], json.loads(credentials))
        found = ProtonDriveFolder(self.cli, session, save, f"{ROOT}/{path}", ensure=False)
        return found if found.exists(found.path) else None

    def vaults(self, credentials: bytes, save: CredentialsSaver) -> list[str]:
        """The vault folders under ``/my-files/autodo``; creates nothing (SHR-001)."""
        session = cast(dict[str, str], json.loads(credentials))
        root = ProtonDriveFolder(self.cli, session, save, ROOT, ensure=False)
        if f"{PARENT}/" not in root.children(ROOT):
            return []
        found = root.children(f"{ROOT}/{PARENT}")
        return sorted(n[:-1] for n, size in found.items() if size < 0 and _VAULT.match(n[:-1]))


class ProtonDriveFolder:
    """autodo's folder in Proton Drive as a storage backend (STO-001, STO-013.c)."""

    driver = DRIVER
    capabilities = Capabilities(inbox=True, papers=True)

    def __init__(
        self,
        cli: ProtonCli,
        session: dict[str, str],
        save: CredentialsSaver,
        path: str,
        ensure: bool = True,
    ) -> None:
        self.cli = cli
        self.session = session
        self.save = save
        self.path = path
        self.papers_path = PAPERS
        self._index: dict[str, int] | None = None
        self._lock = threading.RLock()
        if ensure:
            self._ensure_folder()

    def describe(self) -> str:
        return f"Proton Drive, folder {self.path}"

    def _call(
        self, args: list[str], files: dict[str, bytes] | None = None
    ) -> tuple[str, dict[str, bytes]]:
        stdout, session, after = self.cli.run(args, self.session, files)
        if session != self.session:
            self.session = session
            self.save(json.dumps(session).encode())
        return stdout, after

    def _run(self, args: list[str], files: dict[str, bytes] | None = None) -> str:
        return self._call(args, files)[0]

    def children(self, path: str) -> dict[str, int]:
        return self._children(path)

    def _children(self, path: str) -> dict[str, int]:
        found: dict[str, int] = {}
        for node in _json_list(self._run(["filesystem", "list", path])):
            name = _node_name(node)
            if name is not None and str(node.get("type", "file")).lower() != "folder":
                found[name] = _node_size(node)
            elif name is not None:
                found.setdefault(f"{name}/", -1)
        return found

    def _ensure_folder(self) -> None:
        self._make(self.path.removeprefix(f"{ROOT}/").split("/"))

    def _make(self, parts: list[str]) -> str:
        """Make the folders ``parts`` from the top of the drive where missing; their path."""
        folder = ROOT
        for part in parts:
            if f"{part}/" not in self._children(folder):
                self._run(["filesystem", "create-folder", folder, part])
            folder = f"{folder}/{part}"
        return folder

    def exists(self, path: str) -> bool:
        """Whether a folder is at the absolute ``path``."""
        parent, _, name = path.rpartition("/")
        try:
            return f"{name}/" in self._children(parent or ROOT)
        except StorageError:
            return False

    def _present(self, path: str) -> bool:
        """Whether a folder is at the absolute ``path``, walking down from the top of the drive.
        Unlike :meth:`exists`, a failing call raises: a move must not take "can't tell" for
        "nothing there" (STO-022, STO-023)."""
        folder = ROOT
        for part in path.removeprefix(f"{ROOT}/").split("/"):
            if f"{part}/" not in self._children(folder):
                return False
            folder = f"{folder}/{part}"
        return True

    def _move(self, source: str, target: str) -> None:
        """Move the folder at the absolute ``source`` to ``target``, a path from the top of the
        drive; never onto an existing folder (STO-022, STO-023)."""
        *parents, name = target.split("/")
        if self._present(f"{ROOT}/{target}"):
            raise FolderTaken(target)
        folder = self._make(parents)
        self._relocate(source, folder, name)

    def _relocate(self, source: str, folder: str, name: str) -> None:
        """Put the node at the absolute ``source`` into the absolute ``folder`` as ``name``.

        The pinned CLI's ``move`` takes no new name, so a new name takes a ``rename`` too: in
        place before the move when the name is free there, else in ``folder`` after it. When the
        second call fails the first is undone, so the node is left where it was.
        """
        parent, _, old = source.rpartition("/")
        if parent == folder:
            if old != name:
                self._run(["filesystem", "rename", source, name])
            return
        if old == name:
            self._run(["filesystem", "move", source, folder])
            return
        there = self._children(parent)
        if name not in there and f"{name}/" not in there:
            self._run(["filesystem", "rename", source, name])
            undo = ["filesystem", "rename", f"{parent}/{name}", old]
            step = ["filesystem", "move", f"{parent}/{name}", folder]
        else:
            self._run(["filesystem", "move", source, folder])
            undo = ["filesystem", "move", f"{folder}/{old}", parent]
            step = ["filesystem", "rename", f"{folder}/{old}", name]
        try:
            self._run(step)
        except StorageError:
            with contextlib.suppress(StorageError):
                self._run(undo)
            raise

    # ── moving the folders (STO-022, STO-023) ───────────────────────────────
    def folder_path(self) -> str:
        return self.path.removeprefix(f"{ROOT}/")

    def move_folder(self, path: str) -> None:
        with self._lock:
            self._move(self.path, path)
            self.path = f"{ROOT}/{path}"
            self._index = None

    def papers_move(self, path: str) -> None:
        with self._lock:
            if path == self.papers_path or not self._present(self._papers):
                return
            self._move(self._papers, path)

    def _names(self, refresh: bool = False) -> dict[str, int]:
        with self._lock:
            if self._index is None or refresh:
                self._index = {
                    unflat(n): size for n, size in self._children(self.path).items() if size >= 0
                }
            return self._index

    def get(self, name: str) -> bytes:
        stored = flat(name)
        with self._lock:
            if name not in self._names():
                raise ObjectMissing(name)
            _, after = self._call(["filesystem", "download", f"{self.path}/{stored}", "{transfer}"])
            data = after.get(stored)
        if data is None:
            raise ObjectMissing(name)
        return data

    def put(self, name: str, data: bytes) -> None:
        stored = flat(name)
        with self._lock:
            self._run(
                [
                    "filesystem",
                    "upload",
                    "--file-conflict-strategy",
                    "create-new-revision",
                    "--skip-thumbnails",
                    f"{{transfer}}/{stored}",
                    self.path,
                ],
                {stored: data},
            )
            self._names()[name] = len(data)

    def list(self, prefix: str = "") -> list[str]:
        return sorted(n for n in self._names(refresh=True) if n.startswith(prefix))

    def delete(self, name: str) -> None:
        stored = flat(name)
        with self._lock:
            if name not in self._names():
                raise ObjectMissing(name)
            self._run(["filesystem", "trash", f"{self.path}/{stored}"])
            self._run(["filesystem", "delete", f"/trash/{stored}"])
            self._names().pop(name, None)

    def stat(self, name: str) -> ObjectInfo | None:
        flat(name)
        size = self._names().get(name)
        if size is None:
            return None
        return ObjectInfo(name, size, datetime.now(UTC))

    # ── the inbox folder (STO-016) ──────────────────────────────────────────
    @property
    def _inbox(self) -> str:
        return f"{self._papers}/{INBOX_FOLDER}"

    def _ensure_inbox(self) -> None:
        """Make the papers folder and its inbox folder while the papers are kept here."""
        with self._lock:
            self._make([*self.papers_path.split("/"), INBOX_FOLDER])

    def inbox_location(self) -> str:
        return f"{self._inbox.removeprefix(ROOT)} in Proton Drive"

    def inbox_list(self) -> list[InboxEntry]:
        self._ensure_inbox()
        found: list[InboxEntry] = []
        folders = [""]
        while folders:
            folder = folders.pop()
            for node in _json_list(self._run(["filesystem", "list", f"{self._inbox}/{folder}"])):
                name = _node_name(node)
                if name is None:
                    continue
                if str(node.get("type", "file")).lower() == "folder":
                    folders.append(f"{folder}{name}/")
                else:
                    found.append(InboxEntry(f"{folder}{name}", _node_size(node), _node_time(node)))
        return sorted(found, key=lambda e: e.path)

    def inbox_get(self, path: str) -> bytes:
        check_inbox_path(path)
        name = path.rsplit("/", 1)[-1]
        with self._lock:
            _, after = self._call(["filesystem", "download", f"{self._inbox}/{path}", "{transfer}"])
        data = after.get(name)
        if data is None:
            raise ObjectMissing(f"{INBOX}/{path}")
        return data

    def inbox_move(self, source: str, target: str) -> None:
        check_inbox_path(source)
        check_inbox_path(target)
        *parts, name = target.split("/")
        with self._lock:
            folder = self._inbox
            for part in parts:
                if f"{part}/" not in self._children(folder):
                    self._run(["filesystem", "create-folder", folder, part])
                folder = f"{folder}/{part}"
            self._relocate(f"{self._inbox}/{source}", folder, name)

    # ── the readable copy of the papers (STO-017) ───────────────────────────
    @property
    def _papers(self) -> str:
        return f"{ROOT}/{self.papers_path}"

    def papers_location(self) -> str:
        return f"{self._papers.removeprefix(ROOT)} in Proton Drive"

    def _papers_nodes(self, folder: str) -> dict[str, dict[str, Any]] | None:
        """The nodes of a folder under the papers folder by name; ``None`` when it is missing."""
        found: dict[str, dict[str, Any]] = {}
        try:
            listed = _json_list(self._run(["filesystem", "list", folder]))
        except StorageError:
            return None
        for node in listed:
            name = _node_name(node)
            if name is not None:
                found[name] = node
        return found

    def papers_put(self, path: str, data: bytes) -> str:
        check_papers_path(path)
        *parts, name = path.split("/")
        with self._lock:
            folder = self._make([*self.papers_path.split("/"), *parts])
            self._run(
                [
                    "filesystem",
                    "upload",
                    "--file-conflict-strategy",
                    "create-new-revision",
                    "--skip-thumbnails",
                    f"{{transfer}}/{name}",
                    folder,
                ],
                {name: data},
            )
        return self.papers_fingerprint(path) or ""

    def papers_remove(self, path: str) -> None:
        check_papers_path(path)
        with self._lock:
            if self.papers_fingerprint(path) is None:
                return
            name = path.rsplit("/", 1)[-1]
            self._run(["filesystem", "trash", f"{self._papers}/{path}"])
            self._run(["filesystem", "delete", f"/trash/{name}"])

    def papers_list(self) -> list[PapersEntry]:
        """Every file under the papers folder outside its Inbox, one ``filesystem list`` per
        folder, with the node's uid as its id when the CLI gives one (STO-025)."""
        found: list[PapersEntry] = []
        folders = [""]
        while folders:
            at = folders.pop()
            nodes = self._papers_nodes(f"{self._papers}/{at}".rstrip("/"))
            for name, node in (nodes or {}).items():
                path = f"{at}{name}"
                if str(node.get("type", "file")).lower() == "folder":
                    if path != INBOX_FOLDER:
                        folders.append(f"{path}/")
                elif listable(path):
                    size = _node_size(node)
                    fingerprint = f"{size}:{_node_time(node).isoformat()}"
                    found.append(PapersEntry(path, size, fingerprint, _node_uid(node)))
        return sorted(found, key=lambda e: e.path)

    def papers_get(self, path: str) -> bytes:
        check_papers_path(path)
        name = path.rsplit("/", 1)[-1]
        with self._lock:
            _, after = self._call(
                ["filesystem", "download", f"{self._papers}/{path}", "{transfer}"]
            )
        data = after.get(name)
        if data is None:
            raise ObjectMissing(path)
        return data

    def papers_fingerprint(self, path: str) -> str | None:
        check_papers_path(path)
        folder, _, name = f"{self._papers}/{path}".rpartition("/")
        nodes = self._papers_nodes(folder)
        node = None if nodes is None else nodes.get(name)
        if node is None or str(node.get("type", "file")).lower() == "folder":
            return None
        return f"{_node_size(node)}:{_node_time(node).isoformat()}"


def _node_time(node: dict[str, Any]) -> datetime:
    for key in ("modificationTime", "modifiedTime", "updated"):
        value = node.get(key)
        if isinstance(value, int | float):
            return datetime.fromtimestamp(value, UTC)
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                continue
    return datetime.now(UTC)


def _json_list(stdout: str) -> list[dict[str, Any]]:
    try:
        data = json.loads(stdout or "[]")
    except ValueError:
        raise StorageError("the Proton Drive CLI answered something autodo can't read") from None
    if not isinstance(data, list):
        return []
    return [cast(dict[str, Any], d) for d in cast(list[Any], data) if isinstance(d, dict)]


def _node_name(node: dict[str, Any]) -> str | None:
    name = node.get("name")
    if isinstance(name, dict):  # the SDK's Result shape: {"ok": true, "value": "..."}
        name = cast(dict[str, Any], name).get("value")
    return name if isinstance(name, str) and name else None


def _node_uid(node: dict[str, Any]) -> str | None:
    """The node's uid, which stays when it is moved or renamed; ``None`` when not listed."""
    for key in ("uid", "nodeUid", "linkId"):
        value = node.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def _node_size(node: dict[str, Any]) -> int:
    for key in ("size", "totalStorageSize", "claimedSize"):
        value = node.get(key)
        if isinstance(value, int):
            return value
    revision = node.get("activeRevision")
    if isinstance(revision, dict):
        value = cast(dict[str, Any], revision).get("claimedSize")
        if isinstance(value, int):
            return value
    return 0
