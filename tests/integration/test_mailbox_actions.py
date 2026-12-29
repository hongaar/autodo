"""Mailbox actions on the test IMAP server: the write contract, tools, undo (mail/mailbox-actions).

MBX-001.a/c, MBX-002.a, MBX-003.a/b, MBX-004.a/b/c, MBX-005.a/b, MBX-006.a/b, MBX-007.a/b,
MBX-008.a, MBX-009.a.
"""

from __future__ import annotations

import ssl
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from autodo.core.jobs import JobStatus
from autodo.core.mail.rules import TidyFields
from autodo.ports.assistant import Action, State
from tests.fixtures.imap_server import ImapTestServer, bridge_like
from tests.fixtures.triage import CREATE, LABEL, MARK_READ, MOVE, TOOLS, Triaged, triaged

READS = {
    "CAPABILITY",
    "STARTTLS",
    "LOGIN",
    "LIST",
    "STATUS",
    "EXAMINE",
    "UID SEARCH",
    "UID FETCH",
    "NOOP",
    "LOGOUT",
}
WRITES = {"SELECT", "UID STORE", "UID COPY", "UID MOVE", "CREATE"}
LABEL_BOXES = TidyFields("label mailboxes", "Labels/", "\\Archive")
PROTON = TidyFields("label mailboxes", "Labels/", "\\Archive")


@pytest.fixture
def t(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as made:
        yield made


def _with(tmp_path: Path, make: Callable[[ssl.SSLContext], ImapTestServer]):
    from tests.fixtures.mail import tls

    cert = tls()
    server = make(cert.context)
    return triaged(tmp_path, server, cert)


def _undo_all(t: Triaged, *subjects: str) -> None:
    applied: list[Action] = []
    for subject in subjects:
        applied += [a for a in t.actions(subject) if a.state is State.APPLIED]
    for action in sorted(applied, key=lambda a: a.id, reverse=True):
        t.instance.assistant.undo("alex", action.id)


def _where(t: Triaged, subject: str) -> list[str]:
    return sorted(f.name for f in t.server.folders.values() if t.server.message(f.name, subject))


# ── the write contract (MBX-001) ────────────────────────────────────────────
@pytest.mark.spec("MBX-001.a")
def test_mailbox_actions_send_only_the_allowed_commands(t: Triaged) -> None:
    t.server.add_folder("Labels/Household")
    t.server.add_folder("Labels/Document")
    t.server.add_folder("Labels/Noise")
    t.add(tidy_fields=LABEL_BOXES)
    t.levels("act_with_undo")
    t.decisions["Invoice"] = ("document", 0.9, "an invoice")
    t.decisions["Sale"] = ("noise", 0.9, "a sale")
    t.deliver("Invoice")
    t.deliver("Sale")
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text
    t.put_away("Invoice")
    assert {a.tool for a in t.actions("Invoice")} == {LABEL, MARK_READ, MOVE}
    _undo_all(t, "Invoice", "Sale")
    assert set(t.server.names()) <= READS | WRITES
    assert {"UID STORE", "UID COPY", "UID MOVE"} <= set(t.server.names())
    assert sorted(t.server.subjects("INBOX")) == ["Invoice", "Sale"]
    assert t.flags("INBOX", "Invoice") == set() and t.flags("INBOX", "Sale") == set()
    for name in ("Archive", "Labels/Noise", "Labels/Household", "Labels/Document"):
        assert t.server.subjects(name) == []


@pytest.mark.spec("MBX-001.c")
def test_reading_stays_read_only(t: Triaged) -> None:
    t.add()
    t.levels("act_with_undo")
    status, _ = t.sweep()
    assert status is JobStatus.SUCCEEDED
    assert t.writes() == []
    assert "SELECT" not in [c.name for c in t.server.commands[t.mark :]]


# ── the tools (MBX-002) ─────────────────────────────────────────────────────
@pytest.mark.spec("MBX-002.a")
def test_the_tools_and_their_defaults(t: Triaged) -> None:
    rows = {r.tool.name: r for r in t.instance.assistant.levels(t.household)}
    effects = {name: e.value for name in TOOLS if (e := rows[name].tool.effect) is not None}
    assert effects == {
        MARK_READ: "external_reversible",
        LABEL: "external_reversible",
        MOVE: "external_reversible",
        CREATE: "external_irreversible",
    }
    assert {rows[name].level.value for name in TOOLS} == {"suggest"}
    assert all(rows[name].tool.module == "mail" for name in TOOLS)
    assert [lv.value for lv in rows[CREATE].allowed] == ["off", "suggest"]


# ── mark read (MBX-003) ─────────────────────────────────────────────────────
@pytest.mark.spec("MBX-003.a")
def test_mark_read_and_undo(t: Triaged) -> None:
    t.add()
    t.level(MARK_READ, "act_with_undo")
    t.decisions["Flagged"] = ("noise", 0.9, "noise")
    t.deliver("Flagged", flags=("\\Flagged",))
    t.sweep()
    assert t.flags("INBOX", "Flagged") == {"\\Flagged", "\\Seen"}
    (read,) = t.by_tool("Flagged", MARK_READ)
    t.instance.assistant.undo("alex", read.id)
    assert t.flags("INBOX", "Flagged") == {"\\Flagged"}


@pytest.mark.spec("MBX-003.b")
def test_already_read_mail_is_not_marked(t: Triaged) -> None:
    t.add()
    t.deliver("Read already", flags=("\\Seen",))
    t.sweep()
    assert t.by_tool("Read already", MARK_READ) == []
    assert {a.tool for a in t.actions("Read already")} == {LABEL}
    t.put_away("Read already")
    assert {a.tool for a in t.actions("Read already")} == {LABEL, MOVE}


# ── labels (MBX-004) ────────────────────────────────────────────────────────
@pytest.mark.spec("MBX-004.a")
def test_a_keyword_label_and_undo(t: Triaged) -> None:
    t.add()
    t.level(LABEL, "act_with_undo")
    t.decisions["Reply"] = ("action", 0.9, "needs a reply")
    t.deliver("Reply")
    t.sweep()
    assert t.flags("INBOX", "Reply") == {"Household", "Action"}
    (action,) = [a for a in t.by_tool("Reply", LABEL) if a.inputs["label"] == "Action"]
    t.instance.assistant.undo("alex", action.id)
    assert t.flags("INBOX", "Reply") == {"Household"}


@pytest.mark.spec("MBX-004.c")
def test_a_server_that_cannot_keep_keywords(t: Triaged) -> None:
    t.server.permanent_flags = ("\\Seen", "\\Deleted")
    added = t.add()
    t.level(LABEL, "act_with_undo")
    t.decisions["Reply"] = ("action", 0.9, "needs a reply")
    t.deliver("Reply")
    t.sweep()
    assert t.by_tool("Reply", LABEL) == []
    assert t.flags("INBOX", "Reply") == set()
    result = t.instance.mail.test_connection("alex", added.id)
    assert "this server can't keep labels as keywords" in result.message


@pytest.mark.spec("MBX-004.b")
def test_a_label_mailbox_and_undo(t: Triaged) -> None:
    t.server.add_folder("Labels/Household")
    t.add(tidy_fields=LABEL_BOXES)
    t.level(LABEL, "act_with_undo")
    t.deliver("Closed")
    t.sweep()
    t.put_away("Closed")
    assert t.server.subjects("Labels/Household") == ["Closed"]
    assert _where(t, "Closed") == ["Archive", "Labels/Household"]
    (label,) = t.by_tool("Closed", LABEL)
    t.instance.assistant.undo("alex", label.id)
    assert t.server.subjects("Labels/Household") == []
    assert _where(t, "Closed") == ["Archive"]
    view = t.instance.mail.view(t.mail("Closed").item_id)
    assert [loc.mailbox for loc in view.locations] == ["Archive"]


# ── moves (MBX-005) ─────────────────────────────────────────────────────────
@pytest.mark.spec("MBX-005.a")
def test_move_and_undo(t: Triaged) -> None:
    t.add()
    t.deliver("Done")
    t.sweep()
    t.put_away("Done")
    item_id = t.mail("Done").item_id
    assert _where(t, "Done") == ["Archive"]
    assert [loc.mailbox for loc in t.instance.mail.view(item_id).locations] == ["Archive"]
    (move,) = t.by_tool("Done", MOVE)
    t.instance.assistant.undo("alex", move.id)
    assert _where(t, "Done") == ["INBOX"]
    assert [loc.mailbox for loc in t.instance.mail.view(item_id).locations] == ["INBOX"]


@pytest.mark.spec("MBX-005.c")
def test_undone_after_the_folder_changed(t: Triaged) -> None:
    t.server.add_folder("Done")
    c = t.add(tidy_fields=TidyFields("keywords", "", "Done"))
    t.deliver("Filed")
    t.sweep()
    t.put_away("Filed")
    assert _where(t, "Filed") == ["Done"]
    t.instance.mail.set_tidy("alex", c.id, True, "keywords", "", "\\Archive")
    (move,) = t.by_tool("Filed", MOVE)
    t.instance.assistant.undo("alex", move.id)
    assert _where(t, "Filed") == ["INBOX"]


@pytest.mark.spec("MBX-005.b")
def test_no_move_no_moves(tmp_path: Path) -> None:
    def make(context: ssl.SSLContext) -> ImapTestServer:
        server = ImapTestServer(capabilities=("IMAP4rev1", "STARTTLS", "UIDPLUS"), context=context)
        server.add_folder("Archive", "\\Archive")
        return server

    with _with(tmp_path, make) as t:
        c = t.add()
        t.levels("act_with_undo")
        t.decisions["Sale"] = ("noise", 0.9, "a sale")
        t.deliver("Sale")
        t.sweep()
        assert t.by_tool("Sale", MOVE) == []
        assert {a.tool for a in t.actions("Sale")} == {LABEL, MARK_READ}
        sent = [c.name for c in t.server.commands]
        assert "UID COPY" not in sent and "EXPUNGE" not in sent
        assert not any("\\Deleted" in c.args for c in t.server.commands if c.name == "UID STORE")
        result = t.instance.mail.test_connection("alex", c.id)
        assert "moves not supported" in result.message


# ── creating a missing mailbox (MBX-006) ────────────────────────────────────
@pytest.mark.spec("MBX-006.a")
def test_a_missing_label_is_proposed_once(t: Triaged) -> None:
    t.add(tidy_fields=LABEL_BOXES)
    t.level(LABEL, "act")
    t.deliver("First")
    t.deliver("Second")
    t.sweep()
    creates = [a for s in ("First", "Second") for a in t.by_tool(s, CREATE)]
    assert len({a.id for a in creates}) == 1
    (create,) = {a.id: a for a in creates}.values()
    assert create.inputs["mailbox"] == "Labels/Household" and create.state is State.PROPOSED
    for subject in ("First", "Second"):
        view = t.instance.mail.view(t.mail(subject).item_id)
        assert [w.mailbox for w in view.waiting] == ["Labels/Household"]
        assert t.by_tool(subject, LABEL) == []
    t.instance.assistant.approve("alex", create.id)
    assert "Labels/Household" in t.server.folders
    status, text = t.sweep()
    assert status is JobStatus.SUCCEEDED, text
    assert sorted(t.server.subjects("Labels/Household")) == ["First", "Second"]
    for subject in ("First", "Second"):
        assert t.instance.mail.view(t.mail(subject).item_id).waiting == ()


@pytest.mark.spec("MBX-006.b")
def test_nothing_is_created_outside_the_prefix(t: Triaged) -> None:
    t.add(tidy_fields=LABEL_BOXES)
    t.level(LABEL, "act")
    t.decisions["Sale"] = ("noise", 0.9, "a sale")
    t.deliver("Sale")
    t.sweep()
    (create,) = t.by_tool("Sale", CREATE)
    assert create.inputs["mailbox"] == "Labels/Noise"
    t.instance.assistant.approve("alex", create.id)
    created = [c.args for c in t.server.commands if c.name == "CREATE"]
    assert created == ['"Labels/Noise"']
    t.sweep()
    assert t.server.subjects("Labels/Noise") == ["Sale"]


# ── the right message, or none (MBX-007) ────────────────────────────────────
@pytest.mark.spec("MBX-007.a")
def test_a_renumbered_mailbox(t: Triaged) -> None:
    t.add()
    t.deliver("Keep")
    t.decisions["Move me"] = ("noise", 0.9, "a sale")
    t.deliver("Move me")
    t.sweep()
    t.server.renumber("INBOX")
    (move,) = t.by_tool("Move me", MOVE)
    done = t.instance.assistant.approve("alex", move.id)
    assert done.state == "applied", done.error
    assert _where(t, "Move me") == ["Archive"]
    assert _where(t, "Keep") == ["INBOX"]
    assert t.flags("INBOX", "Keep") == set()


@pytest.mark.spec("MBX-007.b")
def test_a_message_that_is_gone(t: Triaged) -> None:
    t.add()
    t.decisions["Gone"] = ("noise", 0.9, "a sale")
    t.deliver("Gone")
    t.sweep()
    inbox = t.server.folders["INBOX"]
    inbox.messages = [m for m in inbox.messages if m is not t.server.message("INBOX", "Gone")]
    (read,) = t.by_tool("Gone", MARK_READ)
    done = t.instance.assistant.approve("alex", read.id)
    assert (done.state, done.error) == ("failed", "message not found")
    assert "UID STORE" not in [c.name for c in t.server.commands]


# ── failed writes (MBX-008) ─────────────────────────────────────────────────
@pytest.mark.spec("MBX-008.a")
def test_the_server_refuses_a_move(t: Triaged) -> None:
    t.add()
    t.level(MARK_READ, "act_with_undo")
    t.level(MOVE, "act_with_undo")
    t.server.refuse = {"UID MOVE"}
    t.decisions["Sale"] = ("noise", 0.9, "a sale")
    t.deliver("Sale")
    status, text = t.sweep()
    assert status is JobStatus.FAILED and text.startswith("imap-test: 1 action failed"), text
    assert "refused by the test server" in text, text
    assert "\\Seen" in t.flags("INBOX", "Sale")
    (move,) = t.by_tool("Sale", MOVE)
    assert move.state is State.FAILED
    assert move.error is not None and "refused by the test server" in move.error


# ── a bridge-like server end to end (MBX-009) ───────────────────────────────
@pytest.mark.spec("MBX-009.a")
def test_from_triage_to_undo_on_a_bridge_like_server(tmp_path: Path) -> None:
    def make(context: ssl.SSLContext) -> ImapTestServer:
        server = bridge_like(context)
        server.add_folder("Labels/Household")
        server.add_folder("Labels/Noise")
        return server

    with _with(tmp_path, make) as t:
        t.add(tidy_fields=PROTON)
        t.levels("act_with_undo")
        t.decisions["Sale"] = ("noise", 0.9, "a sale")
        t.decisions["Closed"] = ("fyi", 0.9, "school closed")
        t.deliver("Sale")
        t.deliver("Closed")
        status, text = t.sweep()
        assert status is JobStatus.SUCCEEDED, text
        assert _where(t, "Sale") == ["Archive", "Labels/Noise"]
        assert "\\Seen" in t.flags("Archive", "Sale")
        assert _where(t, "Closed") == ["INBOX", "Labels/Household"]
        assert t.flags("INBOX", "Closed") == set()
        t.put_away("Closed")
        assert _where(t, "Closed") == ["Archive", "Labels/Household"]
        assert "\\Seen" in t.flags("Archive", "Closed")
        _undo_all(t, "Sale", "Closed")
        assert _where(t, "Sale") == ["INBOX"] and _where(t, "Closed") == ["INBOX"]
        assert t.flags("INBOX", "Sale") == set() and t.flags("INBOX", "Closed") == set()
        assert set(t.server.names()) <= READS | WRITES
        writes = [c for c in t.server.commands if c.name in WRITES]
        assert writes and not any("All Mail" in c.args for c in writes)
