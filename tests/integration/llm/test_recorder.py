"""The recorder: the text of the last model calls, in memory only.

LLM-022.d, LLM-023, LLM-024, LLM-025, RED-012, CFG-048 in the service.
"""

from __future__ import annotations

import json
import logging
import secrets as random
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from autodo.adapters.llm.fake import FakeFactory
from autodo.adapters.names.fake import FakeNameFinder
from autodo.adapters.scheduler import Scheduler
from autodo.core import redaction as secrets
from autodo.core.llm.gateway import GatewayError
from autodo.core.llm.recorder import MAX_BYTES, MAX_CALLS, RecordedCall, Recorder
from autodo.core.llm.redaction import HiddenBy, KnownValue
from autodo.instance import Instance
from autodo.llm import ActionRefused
from autodo.ports.llm import ModelAnswer, Unreachable
from autodo.search import EMBED_WORKLOAD
from tests.fixtures.fake_drive import FakeGoogle
from tests.fixtures.instance import PASSWORD, reopen
from tests.fixtures.llm import Rig, make_rig, summary
from tests.fixtures.scopes import line
from tests.fixtures.sharing import connect_google, drivers, join
from tests.fixtures.synthetic.camt import fake_iban

MESSAGE = {"subject": "Synthetic subject", "body": "Synthetic body text."}
NOW = datetime(2026, 12, 1, 9, 40, tzinfo=UTC)


def database(instance: Instance) -> str:
    """Every row of every table as text."""
    found: list[str] = []
    with instance.store.session() as session:
        c = session.c  # type: ignore[attr-defined]
        tables = c.exec_driver_sql("select name from sqlite_master where type = 'table'")
        for (name,) in list(tables):
            found += [str(tuple(r)) for r in c.exec_driver_sql(f'select * from "{name}"')]  # noqa: S608
    return "\n".join(found)


def audit(rig: Rig) -> list[tuple[str, str]]:
    with rig.instance.store.session() as session:
        return [
            (e.code, e.actor)
            for e in session.list_events(0, 50)
            if e.code.startswith("ai.recorder")
        ]


def only(rig: Rig) -> RecordedCall:
    [call] = rig.llm.recorded("alex")
    return call


def made(number: int, body: str = "x", at: datetime = NOW) -> RecordedCall:
    return RecordedCall(
        str(number), at, "test.summary", "s", "m", True, "accepted", "", 900, 5, 1, 1, 0,
        "", body, "", "",
    )  # fmt: skip


@pytest.fixture
def online(rig: Rig) -> Rig:
    """An online model, chosen."""
    rig.add("online", "cloud", price_in="1.00", price_out="1.00")
    return rig


# ── LLM-023 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("LLM-023.a")
def test_off_by_default(online: Rig) -> None:
    online.model("online", summary())
    online.call("test.summary", MESSAGE)
    assert online.llm.recording() is None
    assert online.llm.recorded("alex") == []
    assert online.llm.recorder.calls("alex") == []


@pytest.mark.spec("LLM-023.b")
def test_it_stops_after_a_day_without_anyone_looking(online: Rig) -> None:
    online.model("online", summary())
    clock = online.claimed.clock
    clock.now = NOW
    online.llm.start_recording("alex")
    clock.advance(hours=1)
    online.call("test.summary", MESSAGE)
    scheduler = Scheduler(
        lambda _job, _stop: None,
        lambda: {},
        clock,
        intervals=lambda: {},
        every_tick=online.llm.end_recording,
    )
    clock.now = NOW + timedelta(hours=23, minutes=59)
    scheduler.run_due()
    assert len(online.llm.recorder.calls("alex")) == 1
    clock.now = NOW + timedelta(hours=24)
    scheduler.run_due()
    assert online.llm.recorder.recording() is None
    assert online.llm.recorder.calls("alex") == []
    assert audit(online) == [("ai.recorder_ended", "system"), ("ai.recorder_on", "user:alex")]


@pytest.mark.spec("LLM-023.b")
def test_a_call_after_the_day_is_not_recorded(online: Rig) -> None:
    online.model("online", summary())
    online.llm.start_recording("alex")
    online.claimed.clock.advance(hours=24)
    online.call("test.summary", MESSAGE)
    assert online.llm.recorder.calls("alex") == []


@pytest.mark.spec("LLM-023.c")
def test_stopping_deletes(online: Rig) -> None:
    online.model("online", summary())
    online.llm.start_recording("alex")
    online.call("test.summary", MESSAGE)
    assert len(online.llm.recorded("alex")) == 1
    online.llm.stop_recording("sam")
    online.llm.start_recording("alex")
    assert online.llm.recorded("alex") == []
    assert ("ai.recorder_off", "user:sam") in audit(online)


def test_turning_it_on_twice_changes_nothing(online: Rig) -> None:
    online.llm.start_recording("alex")
    first = online.llm.recording()
    online.claimed.clock.advance(hours=1)
    online.llm.start_recording("sam")
    assert online.llm.recording() == first
    assert audit(online) == [("ai.recorder_on", "user:alex")]


@pytest.mark.spec("LLM-023.d")
def test_the_oldest_drop_out(online: Rig) -> None:
    online.model("online", summary())
    online.llm.start_recording("alex")
    for number in range(MAX_CALLS + 1):
        online.call("test.summary", {"subject": f"Number {number}", "body": "Text."})
    subjects = [json.loads(c.input_json)["subject"] for c in online.llm.recorded("alex")]
    assert subjects == [f"Number {n}" for n in range(MAX_CALLS, 0, -1)]


@pytest.mark.spec("LLM-023.e")
def test_at_most_ten_megabytes() -> None:
    recorder = Recorder()
    recorder.start("alex", NOW)
    for number in range(9):
        recorder.add(made(number, "x" * 1_000_000))
    recorder.add(made(9, "x" * 2_000_000))
    kept = recorder.calls("alex")
    assert [c.id for c in kept] == ["9", "8", "7", "6", "5", "4", "3", "2", "1"]
    assert sum(c.size for c in kept) == MAX_BYTES


@pytest.mark.spec("LLM-023.e")
def test_a_call_over_the_limit_keeps_only_its_measurements() -> None:
    recorder = Recorder()
    recorder.start("alex", NOW)
    recorder.add(made(1))
    recorder.add(made(2, "x" * (MAX_BYTES + 1)))
    large, small = recorder.calls("alex")
    assert (large.left_out, large.input_json, large.tokens_in) == (True, "", 1)
    assert (small.left_out, small.input_json) == (False, "x")


@pytest.mark.spec("LLM-023.f")
def test_checks_and_vectors_are_left_out(online: Rig) -> None:
    online.model("online", {"ok": True, "confidence": 1})
    online.model("local-embed")
    online.add("local-embed", embedding=True)
    online.llm.start_recording("alex")
    [service] = [s for s in online.llm.services() if s.name == "online"]
    assert online.llm.check_service("alex", service.id)[0]
    online.llm.gateway.embed(EMBED_WORKLOAD, ["A synthetic text."], "user:alex")
    assert len(online.attempts()) == 2
    assert online.llm.recorded("alex") == []


# ── LLM-024, LLM-022.d ─────────────────────────────────────────────────────
@pytest.mark.spec("LLM-024.a")
def test_what_was_sent_and_what_came_back(online: Rig) -> None:
    fake = online.model("online", summary("About [NAME_1]."))
    online.hide("Jan Jansen")
    online.llm.start_recording("alex")
    outcome = online.call("test.summary", {"subject": "S", "body": "Jan Jansen wrote."})
    assert outcome.output["summary"] == "About Jan Jansen."
    call = only(online)
    [request] = fake.received
    assert (call.instructions, call.input_json) == (request.instructions, request.input_json)
    assert json.loads(call.input_json)["body"] == "[NAME_1] wrote."
    assert json.loads(call.answer)["summary"] == "About [NAME_1]."
    assert [(h.placeholder, h.value) for h in call.hidden] == [("[NAME_1]", "Jan Jansen")]
    assert (call.id, call.at) == (outcome.call_id, online.claimed.clock())
    assert (call.workload, call.service, call.model) == ("test.summary", "online", "online")
    assert (call.latency_ms, call.tokens_in, call.tokens_out, call.cost_micro) == (5, 100, 20, 120)
    assert (call.confidence_pm, call.outcome, call.local) == (900, "accepted", False)


@pytest.mark.spec("LLM-024.b")
def test_an_answer_that_was_not_usable(online: Rig) -> None:
    half = '{"summary": "half'
    online.model("online", ModelAnswer(half, 100, 1024, 5, b"", truncated=True))
    online.llm.start_recording("alex")
    with pytest.raises(GatewayError):
        online.call("test.summary", MESSAGE)
    call = only(online)
    assert (call.answer, call.error) == (half, "cut off at the output limit")
    assert (call.outcome, call.confidence_pm) == ("invalid", None)


@pytest.mark.spec("LLM-024.b")
def test_a_service_that_did_not_answer(online: Rig) -> None:
    online.model("online", Unreachable("no answer"))
    online.llm.start_recording("alex")
    online.call("test.summary", MESSAGE)
    call = only(online)
    assert (call.outcome, call.answer) == ("unreachable", "")
    assert json.loads(call.input_json) == MESSAGE


@pytest.mark.spec("LLM-024.c")
def test_a_model_on_this_computer(rig: Rig) -> None:
    rig.model("laptop", summary())
    rig.add("laptop")
    rig.hide("Jan Jansen")
    rig.llm.start_recording("alex")
    rig.call("test.summary", {"subject": "S", "body": "Jan Jansen wrote."})
    call = only(rig)
    assert json.loads(call.input_json)["body"] == "Jan Jansen wrote."
    assert (call.hidden, call.local) == ((), True)


@pytest.mark.spec("LLM-022.d")
def test_thinking_in_a_recorded_call(online: Rig, caplog: pytest.LogCaptureFixture) -> None:
    marker = "synthetic-marker-5b1c"
    answer = json.dumps(summary())
    online.model("online", ModelAnswer(answer, 10, 5, 5, b"", thinking=marker))
    online.llm.start_recording("alex")
    with caplog.at_level(logging.DEBUG):
        online.call("test.summary", MESSAGE)
    assert only(online).thinking == marker
    assert marker not in database(online.instance)
    assert marker not in caplog.text


@pytest.mark.spec("LLM-024.a")
def test_a_registered_secret_is_left_out(online: Rig) -> None:
    secret = f'pass"{random.token_hex(6)}'
    secrets.register(secret)
    online.model("online", summary(f"It is {secret[5:]}"))
    secrets.register(secret[5:])
    online.llm.start_recording("alex")
    online.call("test.summary", {"subject": "S", "body": f"The password is {secret}."})
    call = only(online)
    assert secret[5:] not in call.input_json + call.answer
    assert json.loads(call.input_json)["body"] == "The password is [secret]."


def test_a_recorded_call_has_no_repr_with_its_text() -> None:
    assert "synthetic-body" not in repr(made(1, "synthetic-body"))


# ── LLM-025 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("LLM-025.a", "LLM-009.b")
def test_nothing_reaches_a_disk(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    google = FakeGoogle()
    rig = make_rig(tmp_path / "alex", cloud_drivers=drivers(google, tmp_path / "p1"))
    rig.instance.add_user("alex", "sam", PASSWORD, PASSWORD)
    rig.instance.scopes.default_area()
    sent, back, hidden = "marker-sent-71c0", "marker-back-52de", "Marker Hidden"
    rig.model("online", summary(back))
    rig.add("online", "cloud")
    rig.hide(hidden)
    with caplog.at_level(logging.DEBUG):
        rig.llm.start_recording("alex")
        rig.call("test.summary", {"subject": sent, "body": f"{hidden} wrote."})
        connect_google(rig.instance)
        run = rig.instance.run_job("sync")
    assert run.status.value == "succeeded", run.message
    call = only(rig)
    assert sent in call.input_json and back in call.answer
    assert [h.value for h in call.hidden] == [hidden]

    vault_id = rig.instance.keys.vault_id
    copy = join(tmp_path / "sam", google, rig.claimed.clock, vault_id)
    places = [database(rig.instance), database(copy), caplog.text]
    raw = [p.read_bytes() for p in rig.claimed.state.rglob("*") if p.is_file()]
    raw += google.content(vault_id).values()
    for marker in (sent, back, hidden):
        assert not any(marker in place for place in places)
        assert not any(marker.encode() in content for content in raw)
    assert "ai.recorder_on" in database(copy)
    copy.close()
    rig.instance.close()


@pytest.mark.spec("LLM-025.b")
def test_a_restart_empties_it(tmp_path: Path) -> None:
    rig = make_rig(tmp_path / "state")
    rig.model("laptop", summary())
    rig.add("laptop")
    rig.llm.start_recording("alex")
    rig.call("test.summary", MESSAGE)
    assert len(rig.llm.recorded("alex")) == 1
    again = reopen(rig.claimed, llm_factory=FakeFactory())
    again.login("alex", PASSWORD)
    assert again.llm.recording() is None
    assert again.llm.recorder.calls("alex") == []
    again.close()


# ── RED-012 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("RED-012.a")
def test_what_hid_each_value(online: Rig) -> None:
    iban = fake_iban(1)
    online.model("online", summary())
    online.hide("Jan Jansen")
    online.llm.start_recording("alex")
    online.llm.gateway.call(
        "test.summary",
        {"subject": "S", "body": f"Jan Jansen paid for my car from {iban}"},
        "user:alex",
        known=[KnownValue("CAR", "my car")],
    )
    assert {h.value: h.by for h in only(online).hidden} == {
        "Jan Jansen": HiddenBy.FINDER,
        "my car": HiddenBy.KNOWN,
        iban: HiddenBy.RULE,
    }


@pytest.mark.spec("RED-012.b")
def test_trying_it_on_a_call_of_a_local_model(rig: Rig) -> None:
    iban = fake_iban(1)
    laptop = rig.model("laptop", summary())
    rig.add("laptop")
    rig.set("ai.hide_names", False)
    rig.hide("Jan Jansen")
    rig.llm.start_recording("alex")
    rig.llm.gateway.call(
        "test.summary",
        {"subject": "S", "body": f"Jan Jansen paid for my car from {iban}"},
        "user:alex",
        known=[KnownValue("CAR", "my car")],
    )
    before = only(rig)
    tried = rig.llm.try_hiding("alex", before.id)
    assert tried is not None
    body = json.loads(tried.input_json)["body"]
    assert body == "[NAME_1] paid for [CAR_1] from [IBAN_1]"
    assert {h.placeholder: (h.value, h.by) for h in tried.hidden} == {
        "[NAME_1]": ("Jan Jansen", HiddenBy.FINDER),
        "[CAR_1]": ("my car", HiddenBy.KNOWN),
        "[IBAN_1]": (iban, HiddenBy.RULE),
    }
    assert len(laptop.received) == 1 and len(rig.attempts()) == 1
    assert only(rig) == before
    assert iban in before.input_json


@pytest.mark.spec("RED-012.b")
def test_the_hiding_is_only_tried_where_it_makes_sense(rig: Rig) -> None:
    rig.model("laptop", summary())
    rig.add("laptop")
    rig.llm.start_recording("alex")
    rig.call("test.summary", MESSAGE)
    call = only(rig)
    assert isinstance(rig.names, FakeNameFinder)
    rig.names.fail = True
    assert rig.llm.try_hiding("alex", call.id) is None
    rig.llm.recorder.add(made(7, "x" * (MAX_BYTES + 1), rig.claimed.clock()))
    with pytest.raises(ActionRefused):
        rig.llm.try_hiding("alex", "7")


# ── CFG-048 ────────────────────────────────────────────────────────────────
@pytest.mark.spec("CFG-048.a", "CFG-048.b")
def test_how_the_model_does_per_task(online: Rig) -> None:
    clock = online.claimed.clock
    fake = online.model("online", summary())
    online.call("test.summary", MESSAGE)
    clock.advance(days=31)
    other = online.model("other", summary())
    before = online.add("other", "cloud", choose=False)
    [chosen] = [s for s in online.llm.services() if s.name == "online"]
    online.choose(before)
    online.call("test.summary", MESSAGE)
    assert len(other.received) == 1
    online.choose(chosen)
    fake.answers = [
        *[summary()] * 7,
        *[summary(confidence=0.3)] * 2,
        "not JSON",
        Unreachable("no answer"),
    ]
    fake.received.clear()
    for _ in range(9):
        online.call("test.summary", MESSAGE)
    with pytest.raises(GatewayError):
        online.call("test.summary", MESSAGE)
    online.call("test.summary", MESSAGE)
    [numbers] = online.llm.numbers()
    assert (numbers.workload, numbers.answers) == ("test.summary", 10)
    assert (numbers.unusable, numbers.unsure) == (1, 2)
    assert (numbers.median_ms, numbers.cost_micro) == (5, 1200)


def test_no_numbers_without_a_model(rig: Rig) -> None:
    assert rig.llm.numbers() == []


def test_the_audit_log_names_no_text(online: Rig) -> None:
    online.llm.start_recording("alex")
    online.llm.stop_recording("alex")
    with online.instance.store.session() as session:
        lines = [line(e) for e in session.list_events(0, 10) if "recorder" in e.code]
    assert len(lines) == 2
