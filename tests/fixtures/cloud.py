"""Cloud storage drivers wired to synthetic fakes: Google's API and the Proton Drive CLI."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

from autodo.adapters.storage.google_drive import Client, GoogleDrive, GoogleDriveFolder
from autodo.adapters.storage.proton_drive import ProtonCli, ProtonDrive, ProtonDriveFolder
from autodo.ports.cloud import CloudDriver, SignedIn, SignIn
from tests.fixtures.fake_drive import FakeGoogle
from tests.fixtures.fake_proton_cli import install

VAULT = "v" * 32
PROTON_HOSTS = ("drive-api.proton.me",)


def finish(sign_in: SignIn, timeout: float = 10.0) -> SignedIn:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        found = sign_in.poll()
        if found is not None:
            return found
        time.sleep(0.02)
    raise AssertionError("the sign-in did not finish")


@dataclass
class FakeProton:
    root: Path
    executable: Path = field(init=False)
    state: Path = field(init=False)

    def __post_init__(self) -> None:
        self.state = self.root / "state"
        self.executable = install(self.root / "bin", self.state)
        (self.root / "shm").mkdir(mode=0o700, exist_ok=True)
        (self.state / "approve").touch()

    def driver(self, shm: Path | None = None) -> ProtonDrive:
        cli = ProtonCli(
            executable=str(self.executable),
            hosts=PROTON_HOSTS,
            shm=shm or self.root / "shm",
        )
        return ProtonDrive(cli)

    def calls(self) -> list[dict[str, object]]:
        path = self.state / "calls.jsonl"
        lines = path.read_text().splitlines() if path.is_file() else []
        return [json.loads(line) for line in lines]

    def folder(self, vault_id: str = VAULT) -> Path:
        return self.state / "drive" / "my-files" / "autodo" / vault_id


def google_driver(google: FakeGoogle) -> GoogleDrive:
    return GoogleDrive(transport=google.http, client=Client("cid", "csecret"), clock=lambda: 0.0)


def google_folder(google: FakeGoogle, vault_id: str = VAULT) -> GoogleDriveFolder:
    driver = google_driver(google)
    signed = finish(driver.start_sign_in())
    return driver.open(signed.credentials, vault_id, lambda _: None)


def proton_folder(proton: FakeProton, vault_id: str = VAULT) -> ProtonDriveFolder:
    driver = proton.driver()
    signed = finish(driver.start_sign_in())
    return driver.open(signed.credentials, vault_id, lambda _: None)


def drivers(google: FakeGoogle, proton: FakeProton) -> dict[str, CloudDriver]:
    return {"proton_drive": proton.driver(), "google_drive": google_driver(google)}


def default_drivers() -> dict[str, CloudDriver]:
    """Every test instance's drivers: Google against a fresh fake, Proton without its CLI."""
    proton = ProtonDrive(ProtonCli(executable="/nonexistent/proton-drive", hosts=PROTON_HOSTS))
    return {"proton_drive": proton, "google_drive": google_driver(FakeGoogle())}


def fake_google(instance: object) -> FakeGoogle:
    """The fake behind an instance's default ``google_drive`` driver."""
    driver = instance.cloud.drivers["google_drive"]  # type: ignore[attr-defined]
    return driver.transport.__self__  # type: ignore[no-any-return]
