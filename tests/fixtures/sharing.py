"""Two instances sharing one vault through a fake Google Drive (platform/shared-data).

``alex-laptop`` is set up with the users ``alex`` and ``sam``, connects the fake Drive and publishes
a generation; ``sam-laptop`` then joins it with ``sam``'s password, as SHR-001.b describes. Both
use one :class:`~tests.fixtures.instance.Clock`, so a test moves time for both. Synthetic only.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

from autodo.core import generations, lease, objects
from autodo.core.lease import LeaseRecord
from autodo.core.objects import ObjectStore
from autodo.instance import Instance
from autodo.restore import Source
from autodo.sharing import Mode
from tests.fixtures.cloud import FakeProton, finish, google_driver
from tests.fixtures.fake_drive import FakeGoogle
from tests.fixtures.instance import PASSWORD, Claimed, Clock, claim, new_instance


@dataclass
class Pair:
    google: FakeGoogle
    clock: Clock
    alex: Instance
    sam: Instance
    alex_claimed: Claimed

    @property
    def vault_id(self) -> str:
        return self.alex.keys.vault_id

    def cloud(self) -> dict[str, bytes]:
        return self.google.content(self.vault_id)

    def tick(self, *instances: Instance) -> None:
        for instance in instances or (self.alex, self.sam):
            instance.sharing.tick()

    def record(self, instance: Instance) -> LeaseRecord:
        name = lease.lease_file(instance.instance_id)
        blob = self.cloud()[name]
        return LeaseRecord.from_json(objects.decrypt(self.alex.keys, name, blob).decode())

    def close(self) -> None:
        self.alex.close()
        self.sam.close()


def drivers(google: FakeGoogle, root: Path) -> dict[str, object]:
    return {"google_drive": google_driver(google), "proton_drive": FakeProton(root).driver()}


def connect_google(instance: Instance, by: str = "alex") -> None:
    instance.cloud.start("google_drive", by)
    for _ in range(400):
        if instance.cloud.poll():
            return
        time.sleep(0.025)
    raise AssertionError("not connected")


def source(instance: Instance) -> Source:
    driver = instance.cloud.drivers["google_drive"]
    signed = finish(driver.start_sign_in())
    return Source(instance, driver, signed.credentials, signed.account)


def join(
    state: Path,
    google: FakeGoogle,
    clock: Clock,
    vault_id: str,
    user: str = "sam",
    machine: str = "sam-laptop",
) -> Instance:
    """A fresh instance that uses the existing data with ``user``'s password (SHR-001.b)."""
    instance = new_instance(state, clock, cloud_drivers=drivers(google, state.parent / "p2"))
    found = source(instance)
    unlocked = found.unlock(vault_id, user, PASSWORD)
    found.commit_fresh(unlocked, found.stage(unlocked), machine)
    instance.sharing.note_user(user)
    return instance


def pair(tmp_path: Path) -> Pair:
    google = FakeGoogle()
    clock = Clock()
    claimed = claim(tmp_path / "alex", clock, cloud_drivers=drivers(google, tmp_path / "p1"))
    alex = claimed.instance
    alex.sharing.note_user("alex")
    alex.add_user("alex", "sam", PASSWORD, PASSWORD)
    alex.scopes.default_area()
    ObjectStore(alex.backend, alex.keys).put(b"synthetic shared object")
    connect_google(alex)
    first = alex.run_job("sync")
    assert first.status.value == "succeeded", first.message
    sam = join(tmp_path / "sam", google, clock, alex.keys.vault_id)
    alex.sharing.tick()  # the holder registers sam-laptop
    alex.run_job("sync")
    sam.sharing.tick()
    assert alex.sharing.mode is Mode.HOLDER
    assert sam.sharing.mode is Mode.READER
    return Pair(google, clock, alex, sam, claimed)


def add_todo(instance: Instance, title: str) -> int:
    scope = instance.scopes.scopes()[0].id
    return instance.todos.add("alex", scope, title)


def titles(instance: Instance) -> list[str]:
    return [t.title for t in instance.todos.todos()]


def newest(p: Pair, instance: Instance) -> generations.GenerationId:
    gen = generations.newest(p.cloud(), instance.instance_id)
    assert gen is not None
    return gen
