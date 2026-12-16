"""An instance with a fake model and a fake Proton Drive, for the file inbox (ingestion/file-inbox).

The fake model places each file by its name and reads its fields as a test scripts them. Files,
names and statements are synthetic (constitution P2).
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sqlalchemy import select

from autodo.adapters.sqlite.tables import inbox_file
from autodo.core.jobs import JobStatus
from autodo.inbox import INBOX_JOB
from autodo.instance import Instance
from autodo.ports.inbox import InboxFile
from autodo.ports.llm import ModelRequest
from tests.fixtures.cloud import FakeProton, drivers
from tests.fixtures.fake_drive import FakeGoogle
from tests.fixtures.llm import Rig, make_rig
from tests.fixtures.ocr import FakeOcr


@dataclass
class Inboxed:
    rig: Rig
    proton: FakeProton
    google: FakeGoogle
    household: int
    bv: int
    places: dict[str, tuple[int, float]] = field(default_factory=dict[str, tuple[int, float]])
    """File name → (scope id, confidence) that ``scope.assign`` answers; others stay put."""
    fields: dict[str, dict[str, Any]] = field(default_factory=dict[str, dict[str, Any]])
    """File name → the fields ``document.extract_fields`` answers; others are ``other``."""
    assign_requests: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    file_requests: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])

    @property
    def instance(self) -> Instance:
        return self.rig.instance

    @property
    def ocr(self) -> FakeOcr:
        engine = self.instance.options.ocr_engine
        assert isinstance(engine, FakeOcr)
        return engine

    def answer(self, request: ModelRequest) -> dict[str, Any]:
        data = json.loads(request.input_json)
        if request.workload == "scope.assign":
            self.assign_requests.append(data)
            found = re.search(r"^File name: (.*)$", data["item"], re.M)
            name = found[1] if found else ""
            scope, confidence = self.places.get(name, (data["default_scope"], 0.9))
            return {"scope_id": scope, "confidence": confidence}
        if request.workload == "archive.taxonomy":
            return {"folders": [], "confidence": 0.9}
        if request.workload == "document.extract_fields":
            self.file_requests.append(data)
            name = data["file"]["name"]
            fields = self.fields.get(name, {"type": "other", "title": name})
            return {"confidence": 0.9, **fields}
        if request.workload == "ledger.categorise":
            return {"placed": [], "confidence": 0.9}
        raise AssertionError(f"unexpected workload {request.workload}")

    # ── cloud storage and the inbox folder ──────────────────────────────────
    def connect_proton(self, default: bool = True, papers: bool = True) -> None:
        """Connect Proton Drive and, with ``papers``, keep the papers there, so its inbox folder
        is the one swept (INB-003)."""
        cloud = self.instance.cloud
        cloud.start("proton_drive", "alex")
        for _ in range(400):
            if cloud.poll():
                break
            time.sleep(0.025)
        else:
            raise AssertionError("Proton Drive did not connect")
        if papers:
            self.instance.paper_copy.set_place("alex", "proton_drive", confirm=True)
        if default:
            self.instance.inbox.set_default_scope("alex", self.household)

    def connect_google(self) -> None:
        cloud = self.instance.cloud
        cloud.start("google_drive", "alex")
        for _ in range(400):
            if cloud.poll():
                return
            time.sleep(0.025)
        raise AssertionError("Google Drive did not connect")

    @property
    def inbox_dir(self) -> Path:
        return self.proton.state / "drive" / "my-files" / "autodo" / "autodo papers" / "Inbox"

    def drop(self, path: str, data: bytes) -> None:
        target = self.inbox_dir / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def in_folder(self) -> list[str]:
        return sorted(
            str(p.relative_to(self.inbox_dir)) for p in self.inbox_dir.rglob("*") if p.is_file()
        )

    def proton_commands(self) -> list[str]:
        return [" ".join(str(a) for a in c["argv"][:2]) for c in self.proton.calls()]  # type: ignore[index]

    # ── the inbox ───────────────────────────────────────────────────────────
    def sweep(self) -> tuple[JobStatus, str]:
        outcome = self.instance.run_job(INBOX_JOB)
        return outcome.status, outcome.message

    def upload(self, *files: tuple[str, str, bytes], scope: int | None = None) -> list[Any]:
        return self.instance.inbox.upload("alex", list(files), scope)

    def files(self) -> list[InboxFile]:
        return inbox_files(self.instance)

    def row(self, name: str) -> InboxFile:
        found = [f for f in self.files() if f.name == name]
        assert found, f"{name} is not in the inbox"
        return found[0]

    def level(self, tool: str, level: str, scope: int | None = None) -> None:
        self.instance.assistant.set_level("alex", scope or self.household, tool, level)


def inbox_files(instance: Instance) -> list[InboxFile]:
    """Every file the inbox took, newest first: tests look at what came in."""
    with instance.store.session() as session:
        return [
            f
            for item_id in session.c.execute(select(inbox_file.c.item_id)).scalars()
            if (f := session.inbox_file(item_id)) is not None
        ][::-1]


@contextmanager
def inboxed(tmp_path: Path) -> Iterator[Inboxed]:
    """An instance with scopes ``Household`` and ``Example BV`` and a local fake model."""
    google = FakeGoogle()
    proton = FakeProton(tmp_path / "proton")
    rig = make_rig(tmp_path / "state", cloud_drivers=drivers(google, proton))
    scopes = rig.instance.scopes
    household = scopes.default_area().id
    bv = scopes.add_scope("alex", "Example BV").id
    scopes.set_charter("alex", household, "Family of four")
    scopes.set_charter("alex", bv, "Dutch BV, quarterly BTW")
    made = Inboxed(rig, proton, google, household, bv)
    rig.model("local-a", made.answer)
    rig.add("local-a", "local")
    try:
        yield made
    finally:
        rig.instance.close()
