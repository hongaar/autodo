"""The mail sweep on a real instance against the test IMAP server (mail/imap-source).

MIN-001.a (sweep), MIN-002.a/c, MIN-003.a/c, MIN-004.a/b/c, MIN-005.a/b, MIN-006.a/b/c,
MIN-009.a/b/c/d, MIN-011.a, MIN-012.a/b, MIN-013.a, CON-008.c, CON-009.b, CON-011.c, CTR-006.f.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from autodo.adapters.mail.imap import ImapSource
from autodo.adapters.scheduler import Scheduler
from autodo.core.generations import PUBLISHED
from autodo.core.jobs import JobStatus
from autodo.core.objects import ObjectStore
from autodo.instance import Instance
from autodo.ports.mail import MailConnectionRecord, MailRecord
from tests.fixtures.imap_server import ImapTestServer, bridge_like, running
from tests.fixtures.instance import PASSWORD, Clock, claim
from tests.fixtures.mail import PASS, USER, Tls, tls
from tests.fixtures.ports import closed_port
from tests.fixtures.scopes import line
from tests.fixtures.sharing import connect_google
from tests.fixtures.synthetic.mail import message, numbered

SWEEP = "mail-sweep"


@dataclass
class Mailed:
    instance: Instance
    clock: Clock
    server: ImapTestServer
    cert: Tls
    household: int
    tmp: Path

    def add(
        self,
        name: str = "imap-test",
        *,
        server: ImapTestServer | None = None,
        port: int | None = None,
        sent: bool = False,
        scope: int | None = None,
        host: str = "127.0.0.1",
    ) -> MailConnectionRecord:
        target = server or self.server
        return self.instance.mail.add_connection(
            "alex",
            name,
            host,
            str(port or target.port),
            "starttls",
            USER,
            PASS,
            str(scope or self.household),
            sent,
        )

    def sweep(self) -> tuple[JobStatus, str]:
        outcome = self.instance.run_job(SWEEP)
        return outcome.status, outcome.message

    def mails(self) -> list[MailRecord]:
        rows, _ = self.instance.mail.mails(None, None, 0)
        return rows

    def items(self) -> int:
        with self.instance.store.session() as session:
            return len(session.items("mail"))

    def events(self) -> list[str]:
        with self.instance.store.session() as session:
            return [line(e) for e in session.list_events(0, 100)]


def _mailed(tmp_path: Path, server: ImapTestServer, cert: Tls) -> Mailed:
    claimed = claim(tmp_path / "state", mail_source=ImapSource(cafile=cert.cafile(tmp_path)))
    instance = claimed.instance
    household = instance.scopes.default_area().id
    return Mailed(instance, claimed.clock, server, cert, household, tmp_path)


@pytest.fixture
def cert() -> Tls:
    return tls()


@pytest.fixture
def mailed(tmp_path: Path, cert: Tls) -> Iterator[Mailed]:
    with running(ImapTestServer(context=cert.context)) as server:
        m = _mailed(tmp_path, server, cert)
        yield m
        m.instance.close()


def _deliver(server: ImapTestServer, raws: list[bytes], folder: str = "INBOX") -> None:
    for raw in raws:
        server.deliver(raw, folder)


# ── MIN-001, MIN-002, MIN-003 ───────────────────────────────────────────────
@pytest.mark.spec("MIN-001.a")
def test_a_sweep_only_examines_and_peeks(mailed: Mailed) -> None:
    mailed.add()
    mailed.sweep()
    _deliver(mailed.server, numbered(3))
    before = mailed.server.flags()
    status, _ = mailed.sweep()
    assert status is JobStatus.SUCCEEDED
    allowed = {"CAPABILITY", "STARTTLS", "LOGIN", "LIST", "STATUS", "EXAMINE"}
    allowed |= {"UID SEARCH", "UID FETCH", "NOOP", "LOGOUT"}
    assert set(mailed.server.names()) <= allowed
    assert "SELECT" not in mailed.server.names()
    assert "INBOX" in mailed.server.examined()
    assert mailed.server.flags() == before
    assert len(mailed.mails()) == 3


@pytest.mark.spec("MIN-002.a")
def test_new_mail_is_imported_in_one_batch(mailed: Mailed) -> None:
    for _ in range(12):  # UIDs 1 to 12 exist before the connection
        mailed.server.deliver(message("old", message_id=None))
    mailed.add()
    mailed.sweep()
    _deliver(mailed.server, numbered(2, start=13))
    status, text = mailed.sweep()
    assert status is JobStatus.SUCCEEDED and text.startswith("imap-test: 2 new"), text
    mails = mailed.mails()
    assert len(mails) == 2 and len({m.batch_id for m in mails}) == 1
    with mailed.instance.store.session() as session:
        locations = sorted(loc.uid for m in mails for loc in session.locations(m.item_id))
    assert locations == [13, 14]


@pytest.mark.spec("MIN-002.c")
def test_catching_up_after_a_stop(mailed: Mailed) -> None:
    mailed.add()
    mailed.sweep()
    old = mailed.instance
    old.close()
    mailed.clock.advance(days=3)
    _deliver(mailed.server, numbered(40))
    mailed.instance = Instance(old.paths.root, mailed.clock, old.options)
    started: list[str] = []

    def run(job: str, *_: object) -> None:
        started.append(job)
        mailed.instance.run_job(job)

    scheduler = Scheduler(
        run,
        mailed.instance.latest_starts,
        mailed.clock,
        ready=lambda: mailed.instance.unlocked,
        intervals=lambda: _only_sweep(mailed.instance),
    )
    assert scheduler.run_due() == []
    mailed.instance.login("alex", PASSWORD)
    mailed.clock.advance(minutes=1)
    assert scheduler.run_due() == [SWEEP]
    assert len(mailed.mails()) == 40


def _only_sweep(instance: Instance) -> dict[str, timedelta]:
    return {k: v for k, v in instance.job_intervals().items() if k == SWEEP}


@pytest.mark.spec("MIN-003.a", "MIN-003.c")
def test_the_raw_message_is_kept_exactly_in_the_default_scope(mailed: Mailed) -> None:
    mailed.add()
    mailed.sweep()
    raw = message("Exact", text="Line one\r\nwith trailing space \r\n")
    mailed.server.deliver(raw)
    mailed.sweep()
    (mail,) = mailed.mails()
    assert mailed.instance.mail.raw(mail.item_id) == raw
    assert mail.scope_id == mailed.household
    with mailed.instance.store.session() as session:
        (item,) = session.items("mail")
    assert item.scope_id == mailed.household and item.created_by == "job:mail-sweep"


@pytest.mark.spec("MIN-003.b")
def test_the_source_is_recorded(mailed: Mailed) -> None:
    c = mailed.add()
    mailed.sweep()
    for _ in range(6):
        mailed.server.deliver(message("before", message_id=None))
    mailed.server.deliver(message("Seven", message_id="<a1@example.com>"))
    mailed.sweep()
    (mail,) = [m for m in mailed.mails() if m.message_id == "<a1@example.com>"]
    view = mailed.instance.mail.view(mail.item_id)
    assert mail.connection_id == c.id and view.connection == c.name
    (location,) = view.locations
    assert (location.mailbox, location.uid) == ("INBOX", 7) and location.uidvalidity > 0
    assert view.batch is not None and mail.batch_id > 0
    assert mail.adapter_version


# ── MIN-004 ─────────────────────────────────────────────────────────────────
def _objects(m: Mailed) -> int:
    store = ObjectStore(m.instance.backend, m.instance.keys)
    shas = {mail.sha256 for mail in m.mails()}
    for sha in shas:
        assert store.get(sha)
    return len(shas)


@pytest.mark.spec("MIN-004.a")
def test_a_second_sweep_imports_nothing_new(mailed: Mailed) -> None:
    c = mailed.add()
    mailed.sweep()
    _deliver(mailed.server, numbered(3))
    mailed.sweep()
    with mailed.instance.store.session() as session:
        session.set_last_uid(c.id, "INBOX", 0)
    status, text = mailed.sweep()
    assert status is JobStatus.SUCCEEDED and text.startswith("imap-test: 0 new"), text
    assert (len(mailed.mails()), mailed.items(), _objects(mailed)) == (3, 3, 3)


@pytest.mark.spec("MIN-004.b")
def test_the_same_mail_in_inbox_and_sent(mailed: Mailed) -> None:
    mailed.server.add_folder("Sent", "\\Sent")
    mailed.add(sent=True)
    mailed.sweep()
    raw = message("To myself", message_id="<self@example.com>")
    mailed.server.deliver(raw, "INBOX")
    mailed.server.deliver(raw, "Sent")
    mailed.sweep()
    (mail,) = mailed.mails()
    with mailed.instance.store.session() as session:
        boxes = sorted(loc.mailbox for loc in session.locations(mail.item_id))
    assert boxes == ["INBOX", "Sent"]


@pytest.mark.spec("MIN-004.c")
def test_a_uidvalidity_reset(mailed: Mailed) -> None:
    mailed.add()
    mailed.sweep()
    _deliver(mailed.server, numbered(3))
    mailed.sweep()
    mailed.server.renumber("INBOX")
    status, text = mailed.sweep()
    assert status is JobStatus.SUCCEEDED
    assert "INBOX was renumbered" in text
    mails = mailed.mails()
    assert len(mails) == 3
    with mailed.instance.store.session() as session:
        locations = [loc for m in mails for loc in session.locations(m.item_id)]
    assert sorted(loc.uid for loc in locations) == [100, 101, 102]
    assert {loc.uidvalidity for loc in locations} == {1001}


# ── MIN-005, MIN-006 ────────────────────────────────────────────────────────
@pytest.mark.spec("MIN-005.a")
def test_existing_mail_is_not_imported(mailed: Mailed) -> None:
    _deliver(mailed.server, numbered(50))
    mailed.add()
    status, text = mailed.sweep()
    assert status is JobStatus.SUCCEEDED and text.startswith("imap-test: 0 new"), text
    assert mailed.mails() == []
    mailed.server.deliver(message("After", message_id="<after@example.com>"))
    mailed.sweep()
    assert [m.subject for m in mailed.mails()] == ["After"]


@pytest.mark.spec("MIN-005.b")
def test_enabling_sent_later(mailed: Mailed) -> None:
    mailed.server.add_folder("Sent", "\\Sent")
    _deliver(mailed.server, numbered(20, prefix="s"), "Sent")
    c = mailed.add()
    mailed.sweep()
    mailed.instance.mail.update_connection(
        "alex", c.id, c.name, c.host, str(c.port), "starttls", c.user, "", str(c.scope_id), True
    )
    mailed.sweep()
    assert mailed.mails() == []
    assert "Sent" in mailed.server.examined()


def _backfill_box(m: Mailed) -> None:
    now = m.clock()
    big = b"x" * (330 * 1024)
    for i in range(12):
        m.server.deliver(
            message(f"Recent {i}", message_id=f"<r{i}@example.com>", text=big.decode()),
            internal_date=now - timedelta(days=1 + 2 * i),
        )
    for i in range(8):
        m.server.deliver(
            message(f"Old {i}", message_id=f"<o{i}@example.com>"),
            internal_date=now - timedelta(days=60 + i),
        )


@pytest.mark.spec("MIN-006.a", "MIN-006.c")
def test_the_estimate_imports_nothing(mailed: Mailed) -> None:
    _backfill_box(mailed)
    c = mailed.add()
    estimate = mailed.instance.mail.estimate(c.id, "30")
    assert (estimate.count, round(estimate.size / 1024 / 1024)) == (12, 4)
    mailed.sweep()
    assert mailed.mails() == []


@pytest.mark.spec("MIN-006.b")
def test_confirming_the_backfill_imports_them(mailed: Mailed) -> None:
    _backfill_box(mailed)
    c = mailed.add()
    mailed.instance.mail.confirm_backfill("alex", c.id, "30")
    status, text = mailed.sweep()
    assert status is JobStatus.SUCCEEDED and text.startswith("imap-test: 12 new"), text
    mails = mailed.mails()
    assert len(mails) == 12 and all(m.backfill for m in mails)
    assert all(m.subject.startswith("Recent") for m in mails)
    (event,) = [e for e in mailed.events() if e.startswith("mail.backfill")]
    assert "days=30" in event and "mails=12" in event
    status, text = mailed.sweep()
    assert status is JobStatus.SUCCEEDED and text.startswith("imap-test: 0 new"), text


@pytest.mark.parametrize("days", ["0", "366", "x"])
@pytest.mark.spec("MIN-006.a")
def test_backfill_days_are_checked(mailed: Mailed, days: str) -> None:
    from autodo.mail import ActionRefused

    c = mailed.add()
    with pytest.raises(ActionRefused, match="from 1 to 365"):
        mailed.instance.mail.estimate(c.id, days)


# ── MIN-009 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("MIN-009.a", "MIN-009.d")
def test_one_unreachable_connection_and_back_again(mailed: Mailed) -> None:
    with closed_port() as port:
        mailed.add("bridge", port=port)
        mailed.add("other")
        mailed.sweep()
        mailed.server.deliver(message("For other", message_id="<o@example.com>"))
        status, text = mailed.sweep()
    assert status is JobStatus.FAILED
    assert "bridge: not reachable" in text and "other: 1 new" in text
    assert [c.name for c in mailed.instance.briefing.build(None).unreachable_mail] == ["bridge"]
    second = ImapTestServer(context=mailed.cert.context)
    with running(second):
        c = next(c for c in mailed.instance.mail.connections() if c.name == "bridge")
        mailed.instance.mail.update_connection(
            "alex",
            c.id,
            c.name,
            c.host,
            str(second.port),
            "starttls",
            c.user,
            "",
            str(c.scope_id),
            False,
        )
        assert mailed.sweep()[0] is JobStatus.SUCCEEDED
    assert mailed.instance.briefing.build(None).unreachable_mail == []


@pytest.mark.spec("MIN-009.b")
def test_a_wrong_password_fails_without_the_password(mailed: Mailed) -> None:
    mailed.add()
    mailed.server.refuse_login = True
    status, text = mailed.sweep()
    assert status is JobStatus.FAILED and "imap-test: login failed" in text
    assert PASS not in text
    (c,) = mailed.instance.mail.connections()
    assert c.state == "login failed"


@pytest.mark.spec("MIN-009.c")
def test_interrupted_mid_sweep(mailed: Mailed) -> None:
    mailed.add()
    mailed.sweep()
    _deliver(mailed.server, numbered(5))
    mailed.server.drop_after = 2
    status, _ = mailed.sweep()
    assert status is JobStatus.FAILED
    assert len(mailed.mails()) == 2
    mailed.server.drop_after = None
    assert mailed.sweep()[0] is JobStatus.SUCCEEDED
    assert len(mailed.mails()) == 5 and _objects(mailed) == 5


# ── MIN-011, MIN-012 ────────────────────────────────────────────────────────
@pytest.mark.spec("MIN-011.a")
def test_only_inbox_and_the_sent_mailbox_are_examined(mailed: Mailed) -> None:
    mailed.server.add_folder("Sent Items", "\\Sent")
    mailed.server.add_folder("All Mail", "\\All")
    mailed.server.add_folder("Labels/Example")
    mailed.add(sent=True)
    mailed.sweep()
    assert mailed.server.examined() == {"INBOX", "Sent Items"}


@pytest.mark.spec("MIN-012.a")
def test_a_message_without_message_id(mailed: Mailed) -> None:
    c = mailed.add()
    mailed.sweep()
    raw = message("No id", message_id=None)
    mailed.server.deliver(raw)
    mailed.sweep()
    with mailed.instance.store.session() as session:
        session.set_last_uid(c.id, "INBOX", 0)
    mailed.sweep()
    mailed.server.deliver(raw.replace(b"No id", b"No iD"))
    mailed.sweep()
    assert len(mailed.mails()) == 2


@pytest.mark.spec("MIN-012.b")
def test_the_servers_own_id_wins(tmp_path: Path, cert: Tls) -> None:
    caps = ("IMAP4rev1", "STARTTLS", "OBJECTID")
    with running(ImapTestServer(context=cert.context, capabilities=caps)) as server:
        m = _mailed(tmp_path, server, cert)
        m.add()
        m.sweep()
        raw = message("Dup", message_id="<dup@example.com>")
        server.deliver(raw, email_id="M1")
        server.deliver(raw, email_id="M2")
        m.sweep()
        assert sorted(x.stable_id for x in m.mails()) == ["emailid:M1", "emailid:M2"]
        m.instance.close()


# ── MIN-013 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("MIN-013.a")
def test_a_bridge_like_server_from_start_to_resync(tmp_path: Path) -> None:
    cert = tls()  # self-signed for 127.0.0.1 only, and its CA is not trusted
    server = bridge_like(cert.context)
    now = datetime(2026, 12, 1, 9, tzinfo=UTC)
    shared = message("In inbox and All Mail", message_id="<shared@example.com>")
    for raw in (shared, message("Second", message_id="<second@example.com>")):
        server.deliver(raw, "INBOX", internal_date=now - timedelta(days=2))
        server.deliver(raw, "All Mail", internal_date=now - timedelta(days=2))
    sent = message("Sent one", message_id="<sent@example.com>")
    server.deliver(sent, "Sent", internal_date=now - timedelta(days=3))
    server.deliver(sent, "All Mail", internal_date=now - timedelta(days=3))
    server.deliver(message("Archived", message_id="<arch@example.com>"), "Archive")
    with running(server):
        claimed = claim(tmp_path / "state", mail_source=ImapSource())
        instance = claimed.instance
        household = instance.scopes.default_area().id
        mail = instance.mail
        c = mail.add_connection(
            "alex",
            "bridge",
            "127.0.0.1",
            str(server.port),
            "starttls",
            USER,
            PASS,
            str(household),
            True,
        )
        tested = mail.test_connection("alex", c.id)
        assert tested.certificate is not None and "LOGIN" not in server.names()
        mail.trust_certificate("alex", c.id, tested.certificate.fingerprint)
        assert mail.test_connection("alex", c.id).state == "reachable"
        before = server.flags()
        mail.confirm_backfill("alex", c.id, "30")
        assert instance.run_job(SWEEP).status is JobStatus.SUCCEEDED
        server.renumber()
        outcome = instance.run_job(SWEEP)
        assert outcome.status is JobStatus.SUCCEEDED, outcome.message
        rows, _ = mail.mails(None, None, 0)
        assert sorted(r.subject for r in rows) == ["In inbox and All Mail", "Second", "Sent one"]
        assert server.examined() == {"INBOX", "Sent"}
        allowed = {"CAPABILITY", "STARTTLS", "LOGIN", "LIST", "STATUS", "EXAMINE"}
        allowed |= {"UID SEARCH", "UID FETCH", "NOOP", "LOGOUT"}
        assert set(server.names()) <= allowed
        assert server.flags() == before
        instance.close()


# ── connections ─────────────────────────────────────────────────────────────
@pytest.mark.spec("CON-008.c")
def test_removing_keeps_the_mail(mailed: Mailed) -> None:
    c = mailed.add()
    mailed.sweep()
    _deliver(mailed.server, numbered(3))
    mailed.sweep()
    mailed.instance.mail.remove_connection("alex", c.id)
    count = len(mailed.server.commands)
    assert mailed.sweep() == (JobStatus.SUCCEEDED, "no mailbox on this computer")
    assert len(mailed.server.commands) == count
    assert len(mailed.mails()) == 3
    assert SWEEP not in mailed.instance.job_intervals()


@pytest.mark.spec("CON-009.b")
def test_a_changed_certificate_is_refused_until_trusted(tmp_path: Path) -> None:
    first, second = tls(), tls()
    server = ImapTestServer(context=first.context)
    with running(server):
        claimed = claim(tmp_path / "state", mail_source=ImapSource())
        instance = claimed.instance
        household = instance.scopes.default_area().id
        mail = instance.mail
        c = mail.add_connection(
            "alex",
            "imap-test",
            "127.0.0.1",
            str(server.port),
            "starttls",
            USER,
            PASS,
            str(household),
            False,
        )
        shown = mail.test_connection("alex", c.id).certificate
        assert shown is not None
        mail.trust_certificate("alex", c.id, shown.fingerprint)
        server.context = second.context
        server.commands.clear()
        outcome = instance.run_job(SWEEP)
        assert outcome.status is JobStatus.FAILED
        assert f"certificate changed: new fingerprint {second.fingerprint}" in outcome.message
        assert "LOGIN" not in server.names()
        (row,) = mail.connections()
        assert row.state == "certificate changed"
        result = mail.test_connection("alex", c.id)
        assert result.state == "certificate changed" and "LOGIN" not in server.names()
        mail.trust_certificate("alex", c.id, second.fingerprint)
        assert instance.run_job(SWEEP).status is JobStatus.SUCCEEDED
        instance.close()


@pytest.mark.spec("CON-011.c")
def test_a_preset_only_fills_in_the_form(tmp_path: Path) -> None:
    cert = tls("imap.example.com")
    server = ImapTestServer(context=cert.context, implicit_tls=True)
    with running(server):
        resolved: list[str] = []

        def resolve(host: str) -> str:
            resolved.append(host)
            return "127.0.0.1"

        source = ImapSource(cafile=cert.cafile(tmp_path), resolve=resolve)
        claimed = claim(tmp_path / "state", mail_source=source)
        instance = claimed.instance
        household = str(instance.scopes.default_area().id)
        mail = instance.mail
        gmail = mail.add_connection(
            "alex", "from-preset", "imap.gmail.com", "993", "tls", USER, PASS, household, False
        )
        mail.update_connection(
            "alex",
            gmail.id,
            "from-preset",
            "imap.example.com",
            str(server.port),
            "tls",
            USER,
            "",
            household,
            False,
        )
        typed = mail.add_connection(
            "alex",
            "typed",
            "imap.example.com",
            str(server.port),
            "tls",
            USER,
            PASS,
            household,
            False,
        )
        assert mail.test_connection("alex", gmail.id).state == "reachable"
        assert instance.run_job(SWEEP).status is JobStatus.SUCCEEDED
        assert set(resolved) == {"imap.example.com"}
        a, b = mail.connection(gmail.id), mail.connection(typed.id)
        fields = (
            "host",
            "port",
            "security",
            "user",
            "password",
            "scope_id",
            "sweep_sent",
            "pinned",
        )
        assert [getattr(a, f) for f in fields] == [getattr(b, f) for f in fields]
        instance.close()


# ── scheduling ──────────────────────────────────────────────────────────────
@pytest.mark.spec("CTR-006.f", "MIN-002.b")
def test_the_sweep_runs_every_interval(mailed: Mailed) -> None:
    mailed.add()
    started: list[str] = []

    def run(job: str, *_: object) -> None:
        started.append(job)
        mailed.instance.run_job(job)

    scheduler = Scheduler(
        run,
        mailed.instance.latest_starts,
        mailed.clock,
        intervals=lambda: _only_sweep(mailed.instance),
    )
    assert scheduler.run_due() == [SWEEP]
    for _ in range(14):
        mailed.clock.advance(minutes=1)
        assert scheduler.run_due() == []
    mailed.clock.advance(minutes=1)
    assert scheduler.run_due() == [SWEEP]
    mailed.instance.mail.set_interval("alex", "60")
    mailed.clock.advance(minutes=59)
    assert scheduler.run_due() == []
    mailed.clock.advance(minutes=1)
    assert scheduler.run_due() == [SWEEP]
    assert started == [SWEEP, SWEEP, SWEEP]
    assert any(e == "mail.interval minutes=60 old=15" for e in mailed.events())


@pytest.mark.spec("STO-028.a")
def test_looking_for_mail_publishes_no_backup(mailed: Mailed) -> None:
    instance = mailed.instance
    connect_google(instance)
    mailed.add()
    with instance.store.session() as session:
        session.set_calendar_feed("alex", "synthetic-hash", None, mailed.clock())
    mailed.sweep()
    assert instance.run_job("sync").message.startswith(PUBLISHED)

    mailed.clock.advance(minutes=15)
    assert mailed.sweep()[0] is JobStatus.SUCCEEDED
    with instance.store.session() as session:
        session.calendar_fetched("alex", mailed.clock(), "synthetic calendar app")
    assert instance.run_job("sync").message.startswith("everything is up to date")

    _deliver(mailed.server, numbered(1))
    mailed.sweep()
    assert instance.run_job("sync").message.startswith(PUBLISHED)


def test_a_mailbox_tied_to_another_instance_is_not_swept(mailed: Mailed) -> None:
    c = mailed.add()
    with mailed.instance.store.session() as session:
        session.c.execute(  # type: ignore[attr-defined]
            __import__("sqlalchemy").text("UPDATE mail_connection SET tied_instance_id='other'")
        )
    assert SWEEP not in mailed.instance.job_intervals()
    assert mailed.sweep()[1] == "no mailbox on this computer"
    assert dataclasses.replace(c).id == c.id


# ── problems on Today (BRF-015) ─────────────────────────────────────────────
@pytest.mark.spec("BRF-015.a", "BRF-015.b")
def test_a_mailbox_that_refuses_is_one_fog_card(mailed: Mailed) -> None:
    mailed.add()
    mailed.server.refuse_login = True
    mailed.sweep()
    today = mailed.instance.today
    (c,) = mailed.instance.mail.connections()
    card_id = f"problem:mail:{c.id}"
    problems = [card for card in today.cards() if card.problem]
    assert [p.id for p in problems] == [card_id]
    (problem,) = problems
    assert today.cards()[0].id == card_id
    assert c.user in problem.title and problem.fix == "connections"
    assert not problem.can_later and not problem.can_drop
    assert today.report().weather == "fog"
    assert today.done("alex", card_id) is False
    assert card_id in [card.id for card in today.cards()]
    mailed.server.refuse_login = False
    assert today.done("alex", card_id) is True
    assert card_id not in [card.id for card in today.cards()]


@pytest.mark.spec("BRF-015.c")
def test_checking_a_failed_sweep_again_runs_it(
    mailed: Mailed, monkeypatch: pytest.MonkeyPatch
) -> None:
    mailed.add()
    sweep = mailed.instance.mail.sweep
    broken = True

    def flaky() -> str:
        if broken:
            raise RuntimeError("the mailbox dropped the connection")
        return sweep()

    monkeypatch.setattr(mailed.instance.mail, "sweep", flaky)
    assert mailed.sweep()[0] is JobStatus.FAILED
    today = mailed.instance.today
    card_id = f"problem:job:{SWEEP}"
    assert card_id in [card.id for card in today.cards()]
    assert today.done("alex", card_id) is False
    assert card_id in [card.id for card in today.cards()]
    broken = False
    assert today.done("alex", card_id) is True
    assert card_id not in [card.id for card in today.cards()]
    latest = mailed.instance.histories()[SWEEP].latest
    assert latest is not None and latest.status is JobStatus.SUCCEEDED
    assert latest.started_by == "user:alex"
