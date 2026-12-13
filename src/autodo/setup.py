"""Setting up a new instance from the wizard (spec CFG-020, STO-002, design D7).

The wizard builds the vault in memory; :func:`commit` writes everything only after the recovery
sheet is confirmed, in this order: storage folder, vault header, database, ``instance.json``.
If any step fails, what was written is removed again (CFG-020.b).
"""

from __future__ import annotations

import secrets
import shutil
from pathlib import Path
from typing import TYPE_CHECKING

from autodo import running_version
from autodo.adapters.sqlite.store import SqliteStore
from autodo.adapters.state import InstanceSettings, StorageSettings, save_settings
from autodo.adapters.storage.local_dir import DRIVER, FolderRejected, LocalDir, check_folder
from autodo.core.scopes.stocks import next_stock
from autodo.core.vault import HEADER_NAME, NewVault
from autodo.ports.store import Attribution

if TYPE_CHECKING:
    from autodo.instance import Instance

SETUP_ACTOR = "setup"
FIRST_AREA = {"en": "Household", "nl": "Huishouden"}
"""The one area a fresh instance starts with, the default area, by setup language (SCP-011)."""


class SetupRejected(Exception):
    """A wizard input that may not be used. The message is user-facing."""


def storage_folder(instance: Instance, text: str = "") -> Path:
    """Always ``/state/storage``, in the instance's volume; any other folder is refused
    (STO-002.a, STO-002.b)."""
    folder = instance.paths.default_storage
    cleaned = text.strip()
    if cleaned and Path(cleaned) != folder:
        raise SetupRejected(
            f"autodo always keeps its data in its own volume, at {folder}; "
            "no other storage folder can be chosen"
        )
    try:
        check_folder(folder)
    except FolderRejected as exc:
        raise SetupRejected(str(exc)) from None
    if folder.exists() and any(folder.iterdir()):
        raise SetupRejected(f"{folder} is not empty; choose an empty or new folder")
    return folder


def commit(
    instance: Instance,
    new: NewVault,
    name: str,
    user: str,
    folder: Path,
    language: str = "en",
) -> None:
    """Write the new instance (CFG-020.a). Leaves nothing behind on failure."""
    paths = instance.paths
    instance_id = secrets.token_hex(16)
    created_folder = not folder.exists()
    try:
        backend = LocalDir(folder)
        if backend.stat(HEADER_NAME) is not None:
            raise SetupRejected(f"{folder} already holds a vault")
        backend.put(HEADER_NAME, new.header.to_bytes())
        store = SqliteStore.open(paths.db, new.keys.db)
        try:
            by = Attribution(SETUP_ACTOR, instance_id, instance.clock())
            first = Attribution(f"user:{user}", instance_id, by.at)
            area = FIRST_AREA.get(language, FIRST_AREA["en"])
            with store.session() as session:
                session.add_instance(instance_id, name, by)
                session.add_user(user, by, running_version())
                session.add_event(
                    by, "setup", "computer.set_up", {"name": name, "user": user}, user
                )
                area_id = session.add_scope(area, first)
                session.set_scope_stock(area_id, next_stock(()))
                session.set_default_scope(area_id)
                session.add_event(first, "scope", "area.created", {"area": area}, area)
        finally:
            store.close()
        save_settings(
            paths,
            InstanceSettings(
                instance_id,
                StorageSettings(DRIVER, folder),
                language=language,
                written_by_version=running_version(),
            ),
        )
    except BaseException:
        paths.instance_file.unlink(missing_ok=True)
        shutil.rmtree(paths.db.parent, ignore_errors=True)
        if created_folder:
            shutil.rmtree(folder, ignore_errors=True)
        else:
            (folder / HEADER_NAME).unlink(missing_ok=True)
        raise
    instance.reload()
    instance.attach(new.keys)
