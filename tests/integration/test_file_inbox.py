"""The file inbox: uploads, the folder, placement, routing and archiving (ingestion/file-inbox).

INB-001.a/b, INB-002.a/b/c, INB-003.a/b/c/f/g, INB-004.a/b/c, INB-005.a/b/c/d, INB-007.a/b/c/d,
CTR-006.g. Every file, statement and name is synthetic.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path

import pytest

from autodo.adapters.scheduler import Scheduler
from autodo.core.jobs import JobStatus
from autodo.core.objects import ObjectIntegrityError, ObjectStore
from autodo.inbox import ARCHIVE_TOOL, INBOX_JOB, MAX_SIZE
from autodo.ledger import IMPORT
from autodo.ports.assistant import ASSISTANT, Action, State
from autodo.ports.inbox import CLOUD_FOLDER, UPLOAD, InboxState
from tests.fixtures.inbox import Inboxed, inboxed
from tests.fixtures.synthetic.camt import Entry, Statement, camt053, fake_iban
from tests.fixtures.synthetic.mt940 import mt940
from tests.fixtures.synthetic.pdf import pdf

PDF, PNG = "application/pdf", "image/png"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@pytest.fixture
def i(tmp_path: Path) -> Iterator[Inboxed]:
    with inboxed(tmp_path) as made:
        yield made


def statement(iban: str, closing: str | None = None) -> Statement:
    return Statement(
        iban=iban,
        entries=[
            Entry("-12.00", "2027-01-03", "Example Grocer", description="Groceries"),
            Entry("50.00", "2027-01-25", "Example Customer", description="Payment 17"),
        ],
        closing=closing,
    )


def actions(i: Inboxed, tool: str) -> list[Action]:
    with i.instance.store.session() as session:
        return session.actions(scope_ids=None, tool=tool, states=None, offset=0, limit=100)


def documents(i: Inboxed, item_id: int) -> list[int]:
    return [d.item_id for d in i.instance.archive.documents_from(item_id)]


# ── intake (INB-001) ────────────────────────────────────────────────────────
@pytest.mark.spec("INB-001.a")
def test_a_file_is_kept_and_recorded(i: Inboxed) -> None:
    data = pdf("Example Municipality", "Letter 2027-03")
    (got,) = i.upload(("letter-2027-03.pdf", PDF, data), scope=i.household)
    assert got.refused is None and got.item_id is not None
    row = i.row("letter-2027-03.pdf")
    item = i.instance.scopes.item(row.item_id)
    assert (item.kind, item.scope_id) == ("inbox_file", i.household)
    assert (row.origin, row.uploaded_by, row.size) == (UPLOAD, "alex", len(data))
    store = ObjectStore(i.instance.backend, i.instance.keys)
    assert store.get(row.sha256) == data


@pytest.mark.spec("INB-001.b")
def test_the_same_content_is_taken_once(i: Inboxed) -> None:
    i.connect_proton()
    data = pdf("Example Municipality", "Letter 2027-03")
    i.drop("letter-2027-03.pdf", data)
    assert i.sweep()[0] is JobStatus.SUCCEEDED
    first = i.row("letter-2027-03.pdf")
    assert len(documents(i, first.item_id)) == 1
    calls = (len(i.assign_requests), len(i.file_requests))
    i.upload(("copy.pdf", PDF, data), scope=i.bv)
    i.drop("again.pdf", data)
    assert i.sweep()[0] is JobStatus.SUCCEEDED
    for name in ("copy.pdf", "again.pdf"):
        row = i.row(name)
        assert (row.state, row.duplicate_of) == (InboxState.DUPLICATE, first.item_id)
        assert documents(i, row.item_id) == []
    assert (len(i.assign_requests), len(i.file_requests)) == calls
    assert len(i.instance.archive.documents()) == 1


# ── uploads (INB-002) ───────────────────────────────────────────────────────
@pytest.mark.spec("INB-002.a")
def test_uploading_files_into_a_scope(i: Inboxed) -> None:
    received = i.upload(
        ("invoice.pdf", PDF, pdf("Example Plumbing", "Invoice 2027-001")),
        ("statement.xml", "application/xml", camt053(statement(fake_iban()))),
        scope=i.bv,
    )
    assert len([r for r in received if r.item_id is not None]) == 2
    for name in ("invoice.pdf", "statement.xml"):
        row = i.row(name)
        assert (row.scope_id, row.uploaded_by) == (i.bv, "alex")
        assert i.instance.scopes.item(row.item_id).created_by == "user:alex"
    assert i.assign_requests == []


@pytest.mark.spec("INB-002.b")
def test_a_file_that_is_too_large_is_refused(i: Inboxed) -> None:
    big = b"x" * (MAX_SIZE + 1)
    small = pdf("Example Bakery", "Receipt")
    large, ok = i.upload(("huge.pdf", PDF, big), ("small.pdf", PDF, small), scope=i.household)
    assert large.item_id is None and large.refused is not None and "50 MB" in large.refused
    assert ok.refused is None and ok.item_id is not None
    assert [f.name for f in i.files()] == ["small.pdf"]
    with pytest.raises(ObjectIntegrityError, match="missing"):
        ObjectStore(i.instance.backend, i.instance.keys).get(hashlib.sha256(big).hexdigest())


@pytest.mark.spec("INB-002.c")
def test_an_upload_can_detect_its_scope(i: Inboxed) -> None:
    i.instance.inbox.set_default_scope("alex", i.household)
    i.places["quote-2027-014.pdf"] = (i.bv, 0.9)
    i.upload(("quote-2027-014.pdf", PDF, pdf("Example Supplier", "Quote 2027-014")))
    assert len(i.assign_requests) == 1
    row = i.row("quote-2027-014.pdf")
    assert row.scope_id == i.bv
    assert i.instance.scopes.item(row.item_id).created_by == "user:alex"
    (filed,) = actions(i, "archive.file")
    assert (filed.actor, filed.scope_id) == ("user:alex", i.bv)


# ── the inbox folder (INB-003) ──────────────────────────────────────────────
@pytest.mark.spec("INB-003.a")
def test_files_in_the_folder_are_picked_up(i: Inboxed) -> None:
    i.connect_proton()
    i.drop("Scan 12 March.PDF", pdf("Example Municipality", "Scan"))
    i.drop("bank/Statement Q1.xml", camt053(statement(fake_iban())))
    status, message = i.sweep()
    assert status is JobStatus.SUCCEEDED, message
    assert "2 new files" in message
    scan_row, bank_row = i.row("Scan 12 March.PDF"), i.row("Statement Q1.xml")
    assert (scan_row.origin, scan_row.path) == (CLOUD_FOLDER, "Scan 12 March.PDF")
    assert (bank_row.origin, bank_row.path) == (CLOUD_FOLDER, "bank/Statement Q1.xml")


@pytest.mark.spec("INB-003.b")
def test_known_files_and_the_archive_are_not_taken_again(i: Inboxed) -> None:
    i.connect_proton()
    i.level(ARCHIVE_TOOL, "off")
    i.drop("Scan 12 March.PDF", pdf("Example Municipality", "Scan one"))
    i.drop("archive/old.pdf", pdf("Example Municipality", "Old"))
    assert i.sweep()[0] is JobStatus.SUCCEEDED
    assert [f.name for f in i.files()] == ["Scan 12 March.PDF"]
    status, message = i.sweep()
    assert status is JobStatus.SUCCEEDED and "0 new files" in message, message
    i.drop("Scan 12 March.PDF", pdf("Example Municipality", "Scan two, with more text"))
    status, message = i.sweep()
    assert status is JobStatus.SUCCEEDED and "1 new file " in f"{message} ", message
    names = [f.name for f in i.files()]
    assert names == ["Scan 12 March.PDF", "Scan 12 March.PDF"]
    assert "old.pdf" not in names
    assert not {"filesystem trash", "filesystem delete"} & set(i.proton_commands())
    assert sorted(i.in_folder()) == ["Scan 12 March.PDF", "archive/old.pdf"]


@pytest.mark.spec("INB-003.c")
def test_no_folder_on_google_drive(i: Inboxed) -> None:
    i.connect_google()
    i.instance.paper_copy.set_place("alex", "google_drive", confirm=True)
    i.instance.inbox.set_default_scope("alex", i.household)
    status, message = i.sweep()
    assert status is JobStatus.SKIPPED
    assert "the cloud storage that keeps the papers has no inbox folder" in message
    assert "Google Drive shows autodo only the files it created" in message


@pytest.mark.spec("INB-003.g")
def test_the_default_area_is_used_when_none_is_chosen(i: Inboxed) -> None:
    i.connect_proton(default=False)
    assert not i.inbox_dir.exists()
    assert INBOX_JOB in i.instance.job_intervals()
    status, message = i.sweep()
    assert status is JobStatus.SUCCEEDED, message
    assert i.inbox_dir.is_dir()
    i.drop("letter.pdf", pdf("Example Municipality"))
    status, message = i.sweep()
    assert status is JobStatus.SUCCEEDED, message
    assert i.row("letter.pdf").scope_id == i.household


@pytest.mark.spec("INB-003.f")
def test_no_folder_while_papers_stay_in_autodo(i: Inboxed) -> None:
    i.connect_proton(papers=False)
    i.drop("letter.pdf", pdf("Example Municipality"))
    before = len(i.proton.calls())
    status, message = i.sweep()
    assert status is JobStatus.SKIPPED
    assert "papers are kept only in autodo, so files are uploaded in the app" in message
    assert len(i.proton.calls()) == before
    assert i.files() == []


# ── detecting the scope (INB-004) ───────────────────────────────────────────
@pytest.mark.spec("INB-004.a")
def test_a_folder_file_is_placed_by_scope_assign(i: Inboxed) -> None:
    i.connect_proton()
    i.places["quote-2027-014.pdf"] = (i.bv, 0.9)
    i.drop("quote-2027-014.pdf", pdf("Example Supplier", "Quote 2027-014"))
    assert i.sweep()[0] is JobStatus.SUCCEEDED
    row = i.row("quote-2027-014.pdf")
    assert row.scope_id == i.bv
    (doc,) = i.instance.archive.documents_from(row.item_id)
    assert i.instance.scopes.item(doc.item_id).scope_id == i.bv


@pytest.mark.spec("INB-004.b")
def test_what_the_model_is_sent(i: Inboxed) -> None:
    i.connect_proton()
    lines = [
        f"Line {n:03d} of a long synthetic letter from Example Municipality" for n in range(90)
    ]
    letter = pdf(*lines)
    full, _ = i.instance.archive.read_text("letter.pdf", PDF, letter)
    assert full is not None and len(full) > 5000
    i.drop("letter.pdf", letter)
    i.drop("statement.xml", camt053(statement(fake_iban())))
    assert i.sweep()[0] is JobStatus.SUCCEEDED
    by_name = {r["item"].splitlines()[0]: r["item"] for r in i.assign_requests}
    sent = by_name["File name: letter.pdf"]
    head, _, text = sent.partition("\n\n")
    assert head.splitlines() == [
        "File name: letter.pdf",
        "File type: application/pdf",
        f"Size: {len(letter)} bytes",
    ]
    assert text == full[:2000]
    bank = by_name["File name: statement.xml"]
    assert "\n\n" not in bank and "Example Grocer" not in bank
    assert bank.splitlines()[1] == "File type: application/xml"
    for request in i.assign_requests:
        assert "%PDF" not in str(request) and "<?xml" not in str(request)


@pytest.mark.spec("INB-004.c")
def test_an_unsure_placement_keeps_the_default_scope(i: Inboxed) -> None:
    i.connect_proton()
    i.places["unsure.pdf"] = (i.bv, 0.3)
    i.drop("unsure.pdf", pdf("Example Supplier", "Something"))
    assert i.sweep()[0] is JobStatus.SUCCEEDED
    row = i.row("unsure.pdf")
    item = i.instance.scopes.item(row.item_id)
    assert (row.scope_id, item.needs_review) == (i.household, "low confidence")
    (doc,) = i.instance.archive.documents_from(row.item_id)
    assert i.instance.scopes.item(doc.item_id).scope_id == i.household


# ── routing (INB-005) ───────────────────────────────────────────────────────
@pytest.mark.spec("INB-005.a")
def test_statements_are_imported(i: Inboxed) -> None:
    camt_iban, mt_iban = fake_iban(), fake_iban()
    i.upload(("camt.xml", "application/xml", camt053(statement(camt_iban))), scope=i.household)
    i.upload(("statement.sta", "", mt940(statement(mt_iban))), scope=i.household)
    accounts = {a.iban: a for a in i.instance.ledger.accounts()}
    for iban in (camt_iban, mt_iban):
        assert (accounts[iban].scope_id, accounts[iban].transactions) == (i.household, 2)
    for name in ("camt.xml", "statement.sta"):
        row = i.row(name)
        assert row.state is InboxState.IMPORTED
        assert documents(i, row.item_id) == []
    (tx, *_) = i.instance.ledger.transactions(accounts[camt_iban].id)
    found = i.instance.ledger.transaction(tx.item_id)
    assert found is not None and found[1].source_item == i.row("camt.xml").item_id
    (imported, _) = actions(i, IMPORT)
    assert imported.actor == "user:alex"


@pytest.mark.spec("INB-005.b")
def test_other_files_are_filed_as_documents(i: Inboxed) -> None:
    photo = b"\x89PNG\r\n\x1a\n" + b"synthetic receipt photo"
    i.ocr.scans[photo] = "Example Bakery\nTotal EUR 4.50"
    letter = b"PK\x03\x04 synthetic docx letter"
    i.connect_proton()
    i.drop("invoice.pdf", pdf("Example Plumbing", "Invoice 2027-001", "EUR 123.45"))
    i.drop("receipt.png", photo)
    i.drop("letter.docx", letter)
    assert i.sweep()[0] is JobStatus.SUCCEEDED
    for name in ("invoice.pdf", "receipt.png", "letter.docx"):
        row = i.row(name)
        assert row.state is InboxState.FILED, (name, row.reason)
        (doc,) = i.instance.archive.documents_from(row.item_id)
        assert doc.filename == name
    by_name = {r["file"]["name"]: r["file"] for r in i.file_requests}
    assert "Total EUR 4.50" in by_name["receipt.png"]["text"]
    assert by_name["letter.docx"]["text"] == ""
    assert by_name["letter.docx"]["type"] == DOCX
    assert {a.actor for a in actions(i, "archive.file")} == {ASSISTANT}


@pytest.mark.spec("INB-005.c")
def test_a_refused_statement_is_shown_with_its_reason(i: Inboxed) -> None:
    data = camt053(statement(fake_iban(), closing="9999.99"))
    i.upload(("broken.xml", "application/xml", data), scope=i.household)
    row = i.row("broken.xml")
    assert row.state is InboxState.FAILED and row.reason
    assert i.instance.ledger.accounts() == []
    store = ObjectStore(i.instance.backend, i.instance.keys)
    assert store.get(row.sha256) == data


@pytest.mark.spec("INB-005.d")
def test_a_waiting_extraction_is_tried_again(i: Inboxed) -> None:
    i.connect_proton()
    chosen = i.rig.pause()
    i.drop("later.pdf", pdf("Example Municipality", "Later"))
    assert i.sweep()[0] is JobStatus.SUCCEEDED
    row = i.row("later.pdf")
    assert row.state is InboxState.WAITING
    assert documents(i, row.item_id) == []
    i.rig.resume(chosen)
    status, message = i.sweep()
    assert status is JobStatus.SUCCEEDED and "1 waiting file tried again" in message, message
    assert i.row("later.pdf").state is InboxState.FILED
    assert len(documents(i, row.item_id)) == 1


# ── archiving picked-up files (INB-007) ─────────────────────────────────────
@pytest.mark.spec("INB-007.a")
def test_a_picked_up_file_is_archived(i: Inboxed) -> None:
    i.connect_proton()
    i.drop("bank/Statement Q1.xml", camt053(statement(fake_iban())))
    before = len(i.proton.calls())
    assert i.sweep()[0] is JobStatus.SUCCEEDED
    assert i.in_folder() == ["archive/bank/Statement Q1.xml"]
    (moved,) = actions(i, ARCHIVE_TOOL)
    assert (moved.actor, moved.state) == (ASSISTANT, State.APPLIED)
    assert moved.result == {
        "item_id": i.row("Statement Q1.xml").item_id,
        "from": "bank/Statement Q1.xml",
        "to": "archive/bank/Statement Q1.xml",
    }
    commands = i.proton_commands()[before:]
    assert commands.count("filesystem move") == 1
    assert not {"filesystem upload", "filesystem trash", "filesystem delete"} & set(commands)


@pytest.mark.spec("INB-007.b")
def test_undo_moves_the_file_back(i: Inboxed) -> None:
    i.connect_proton()
    i.drop("Scan 12 March.PDF", pdf("Example Municipality", "Scan"))
    assert i.sweep()[0] is JobStatus.SUCCEEDED
    assert i.in_folder() == ["archive/Scan 12 March.PDF"]
    (moved,) = actions(i, ARCHIVE_TOOL)
    i.instance.assistant.undo("alex", moved.id)
    assert i.in_folder() == ["Scan 12 March.PDF"]
    status, message = i.sweep()
    assert status is JobStatus.SUCCEEDED and "0 new files" in message, message
    assert len(i.files()) == 1
    assert len(actions(i, ARCHIVE_TOOL)) == 1
    assert i.in_folder() == ["Scan 12 March.PDF"]


@pytest.mark.spec("INB-007.c")
def test_a_taken_name_gets_a_number(i: Inboxed) -> None:
    i.connect_proton()
    i.drop("archive/scan.pdf", b"%PDF-1.4 the archived one")
    i.drop("scan.pdf", pdf("Example Municipality", "A new scan"))
    assert i.sweep()[0] is JobStatus.SUCCEEDED
    assert i.in_folder() == ["archive/scan (2).pdf", "archive/scan.pdf"]
    assert (i.inbox_dir / "archive" / "scan.pdf").read_bytes() == b"%PDF-1.4 the archived one"


@pytest.mark.spec("INB-007.d")
def test_autonomy_decides(i: Inboxed) -> None:
    i.connect_proton()
    i.level(ARCHIVE_TOOL, "suggest", i.household)
    i.level(ARCHIVE_TOOL, "off", i.bv)
    i.places["company.pdf"] = (i.bv, 0.9)
    i.drop("home.pdf", pdf("Example Municipality", "Home"))
    i.drop("company.pdf", pdf("Example Supplier", "Company"))
    assert i.sweep()[0] is JobStatus.SUCCEEDED
    assert i.in_folder() == ["company.pdf", "home.pdf"]
    (proposal,) = actions(i, ARCHIVE_TOOL)
    assert (proposal.state, proposal.scope_id) == (State.PROPOSED, i.household)
    i.instance.assistant.approve("alex", proposal.id)
    assert i.in_folder() == ["archive/home.pdf", "company.pdf"]
    assert len(actions(i, ARCHIVE_TOOL)) == 1


# ── the schedule (CTR-006.g) ────────────────────────────────────────────────
@pytest.mark.spec("CTR-006.g")
def test_the_inbox_sweep_runs_every_15_minutes(i: Inboxed) -> None:
    i.connect_proton()
    started: list[str] = []
    clock = i.rig.claimed.clock

    def run(job: str, *_: object) -> None:
        started.append(job)
        i.instance.run_job(job)

    def only_inbox() -> dict[str, timedelta]:
        return {k: v for k, v in i.instance.job_intervals().items() if k == INBOX_JOB}

    scheduler = Scheduler(run, i.instance.latest_starts, clock, intervals=only_inbox)
    assert scheduler.run_due() == [INBOX_JOB]
    for _ in range(14):
        clock.advance(minutes=1)
        assert scheduler.run_due() == []
    clock.advance(minutes=1)
    assert scheduler.run_due() == [INBOX_JOB]
    assert started == [INBOX_JOB, INBOX_JOB]
