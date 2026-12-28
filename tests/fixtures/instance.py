"""Claimed instances in ``tmp_path`` with cheap argon2id, for integration and web tests."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

from autodo import setup
from autodo.core import vault
from autodo.core.vault import KdfParams
from autodo.instance import Instance, Options

PASSWORD = "correct horse battery"  # noqa: S105 - synthetic test password
FAST_KDF = KdfParams(time_cost=1, memory_kib=8, parallelism=1)
INSTANCE_NAME = "alex-laptop"


@dataclass
class Clock:
    now: datetime = field(default_factory=lambda: datetime(2026, 12, 1, 9, 0, tzinfo=UTC))

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **kwargs: float) -> None:
        self.now += timedelta(**kwargs)


@dataclass
class Claimed:
    instance: Instance
    clock: Clock
    recovery_key: str

    @property
    def state(self) -> Path:
        return self.instance.paths.root


def options(**kwargs: object) -> Options:
    """Test options: a fake OCR engine and release feed unless a test brings its own (ARC-010)."""
    from tests.fixtures.ocr import FakeOcr

    kwargs.setdefault("ocr_engine", FakeOcr())
    if "name_finder" not in kwargs:  # never the spaCy pipelines unless a test asks (RED-010)
        from autodo.adapters.names.fake import FakeNameFinder

        kwargs["name_finder"] = FakeNameFinder({})
    if "release_feed" not in kwargs:  # never autodo.now itself (REL-018, constitution P1)
        from tests.fixtures.releases import Network, feed, releases_json

        kwargs["release_feed"] = feed(Network().serve(releases_json()))
    if "bank_networks" not in kwargs:  # never a real bank (constitution P1, P3)
        from tests.fixtures.banks import FakeEnableBanking, FakeRevolut, FakeTrading212

        kwargs["bank_networks"] = {
            "enable-banking": FakeEnableBanking(),
            "revolut-business": FakeRevolut(),
            "trading212": FakeTrading212(),
        }
    if "cloud_drivers" not in kwargs:
        from tests.fixtures.cloud import default_drivers

        kwargs["cloud_drivers"] = default_drivers()
    return Options(kdf=FAST_KDF, **kwargs)  # type: ignore[arg-type]


def new_instance(state: Path, clock: Clock | None = None, **kwargs: object) -> Instance:
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    return Instance(state, clock or Clock(), options(**kwargs))


def claim(
    state: Path,
    clock: Clock | None = None,
    user: str = "alex",
    password: str = PASSWORD,
    storage: Path | None = None,
    **kwargs: object,
) -> Claimed:
    """A set-up, unlocked instance, as the wizard leaves it (CFG-020.a)."""
    clock = clock or Clock()
    instance = new_instance(state, clock, **kwargs)
    new = vault.build(user, password, FAST_KDF)
    folder = setup.storage_folder(instance, "" if storage is None else str(storage))
    setup.commit(instance, new, INSTANCE_NAME, user, folder)
    return Claimed(instance, clock, new.recovery_key)


def reopen(claimed: Claimed, **kwargs: object) -> Instance:
    """The same ``/state`` after a restart: locked, with fresh in-memory state."""
    claimed.instance.close()
    return Instance(claimed.state, claimed.clock, options(**kwargs))
