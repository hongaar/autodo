"""Backup and restore round trip over every table (constitution P8).

An instance holding synthetic data in every table (``tests.fixtures.round_trip``) syncs to a fake
Google Drive. Its laptop is then lost, and a fresh instance restores it from the cloud with the
recovery key. Every row and every object has to come back. A step that adds stored data adds it to
the seed helper, not a new test. Synthetic only (constitution P2).
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time
from pathlib import Path

from autodo.adapters.sqlite.backup_copy import VOLATILE_TABLES, content_digest, row_counts
from autodo.core import generations, objects
from autodo.core.generations import Manifest
from autodo.core.objects import ObjectStore
from tests.fixtures.fake_drive import FakeGoogle
from tests.fixtures.instance import Clock, claim, new_instance
from tests.fixtures.round_trip import MAY_BE_EMPTY, fill
from tests.fixtures.sharing import connect_google, drivers, source
from tools.world import load

NEW_PASSWORD = "a new synthetic passphrase"  # noqa: S105 - synthetic


def test_every_table_comes_back_after_a_restore(tmp_path: Path) -> None:
    google = FakeGoogle()
    today = date.fromisoformat(load()["today"])
    clock = Clock(datetime.combine(today, time(9), UTC))
    claimed = claim(tmp_path / "lost", clock, cloud_drivers=drivers(google, tmp_path / "p1"))
    lost = claimed.instance
    lost.sharing.note_user("alex")
    fill(lost)
    connect_google(lost)
    run = lost.run_job("sync")
    assert run.status.value == "succeeded", run.message

    keys = lost.keys
    counts = row_counts(lost.paths.db, keys.db)
    empty = sorted(table for table, n in counts.items() if n == 0 and table not in MAY_BE_EMPTY)
    assert not empty, f"give these tables rows in tests/fixtures/round_trip.py: {empty}"
    cloud = google.content(keys.vault_id)
    gen = generations.newest(cloud, lost.instance_id)
    assert gen is not None
    manifest = Manifest.from_json(objects.decrypt(keys, gen.manifest, cloud[gen.manifest]).decode())
    assert manifest.row_counts == counts
    digest = content_digest(lost.paths.db, keys.db)
    stored = ObjectStore(lost.backend, keys)
    assert manifest.objects == stored.contents()
    blobs = {sha: stored.get(sha) for sha in manifest.objects.values()}
    lost.close()

    clock.advance(minutes=11)  # the lost laptop's heartbeat goes stale
    fresh = new_instance(tmp_path / "fresh", clock, cloud_drivers=drivers(google, tmp_path / "p2"))
    found = source(fresh)
    unlocked = found.unlock(
        keys.vault_id,
        "alex",
        recovery_key=claimed.recovery_key,
        new_password=NEW_PASSWORD,
        new_password2=NEW_PASSWORD,
    )
    found.commit_fresh(unlocked, found.stage(unlocked, NEW_PASSWORD), "alex-new-laptop")
    restored = row_counts(fresh.paths.db, fresh.keys.db)
    differ = {
        table: (n, restored.get(table))
        for table, n in counts.items()
        if table not in VOLATILE_TABLES and restored.get(table) != n
    }
    assert not differ, f"rows lost or added by the restore (before, after): {differ}"
    assert content_digest(fresh.paths.db, fresh.keys.db) == digest
    fresh.close()
    fresh.login("alex", NEW_PASSWORD)  # the recovery key set a new password
    back = ObjectStore(fresh.backend, fresh.keys)
    assert back.contents() == manifest.objects
    assert {sha: back.get(sha) for sha in blobs} == blobs
