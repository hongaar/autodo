"""The recorder in Privacy (CFG-046, CFG-047, CFG-048): who sees which call, on and off."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from autodo.ports.llm import ModelAnswer
from tests.fixtures.instance import PASSWORD
from tests.fixtures.llm import Rig, make_rig, summary
from tests.fixtures.site import ORIGIN, Site, make_site

PRIVACY = "/api/office/privacy"
RECORDER = f"{PRIVACY}/recorder"
MESSAGE = {"subject": "Synthetic subject", "body": "Jan Jansen wrote."}
HEADERS = {"Origin": ORIGIN}


@pytest.fixture
def rig(tmp_path: Path) -> Iterator[Rig]:
    made = make_rig(tmp_path / "state")
    made.instance.add_user("alex", "sam", PASSWORD, PASSWORD)
    made.hide("Jan Jansen")
    yield made
    made.instance.close()


@pytest.fixture
def site(rig: Rig) -> Site:
    return make_site(rig.instance, rig.claimed.clock)


@pytest.fixture
def alex(site: Site) -> TestClient:
    return site.logged_in("alex")


@pytest.fixture
def sam(site: Site) -> TestClient:
    return site.logged_in("sam")


def fail(rig: Rig) -> None:
    with pytest.raises(Exception, match="no valid output"):
        rig.call("test.summary", MESSAGE)


@pytest.mark.spec("CFG-046.b", "CFG-046.c")
def test_another_user_sees_and_stops_it(rig: Rig, alex: TestClient, sam: TestClient) -> None:
    half = ModelAnswer('{"summary": "half', 100, 1024, 5, b"", truncated=True)
    rig.model("online", summary(), half)
    rig.add("online", "cloud")
    assert alex.get(PRIVACY).json()["recorder"] is None
    assert alex.post(RECORDER, headers=HEADERS).status_code == 200
    rig.call("test.summary", MESSAGE)
    rig.claimed.clock.advance(minutes=1)
    fail(rig)
    recorder = sam.get(PRIVACY).json()["recorder"]
    assert recorder["by"] == rig.instance.profile.name("alex")
    assert recorder["until"].startswith("2026-12-02T09:00")
    assert [(c["sure"], c["problem"]) for c in recorder["calls"]] == [(None, "cut_off"), (90, None)]
    assert sam.get("/api/office").json()["privacy"]["recording"] is True
    call = recorder["calls"][0]["id"]
    assert sam.delete(RECORDER, headers=HEADERS).status_code == 200
    assert alex.get(PRIVACY).json()["recorder"] is None
    assert alex.get(f"{PRIVACY}/calls/{call}").status_code == 404
    assert alex.get("/api/office").json()["privacy"]["recording"] is False


@pytest.mark.spec("CFG-047.a", "LLM-009.b")
def test_one_call_with_its_text(rig: Rig, alex: TestClient) -> None:
    rig.model("online", summary("About [NAME_1]."))
    rig.add("online", "cloud", price_in="1.00", price_out="1.00")
    alex.post(RECORDER, headers=HEADERS)
    rig.call("test.summary", MESSAGE)
    listed = alex.get(PRIVACY)
    assert "wrote." not in listed.text and "Jan Jansen" not in listed.text
    [row] = listed.json()["recorder"]["calls"]
    answer = alex.get(f"{PRIVACY}/calls/{row['id']}")
    assert answer.headers["Cache-Control"] == "no-store"
    call = answer.json()
    assert json.loads(call["input"])["body"] == "[NAME_1] wrote."
    assert json.loads(call["answer"])["summary"] == "About [NAME_1]."
    assert call["hidden"] == [{"placeholder": "[NAME_1]", "value": "Jan Jansen", "by": "finder"}]
    assert (call["online"], call["service"], call["cost_micro"]) == (True, "online", 120)
    assert alex.get(f"{PRIVACY}/calls/{row['id']}/hiding").status_code == 404


@pytest.mark.spec("CFG-047.c")
def test_trying_the_hiding(rig: Rig, alex: TestClient) -> None:
    rig.model("laptop", summary())
    rig.add("laptop")
    alex.post(RECORDER, headers=HEADERS)
    rig.call("test.summary", MESSAGE)
    [row] = alex.get(PRIVACY).json()["recorder"]["calls"]
    tried = alex.get(f"{PRIVACY}/calls/{row['id']}/hiding").json()
    assert json.loads(tried["input"])["body"] == "[NAME_1] wrote."
    assert [h["value"] for h in tried["hidden"]] == ["Jan Jansen"]
    rig.names.fail = True
    failed = alex.get(f"{PRIVACY}/calls/{row['id']}/hiding")
    assert (failed.status_code, failed.json()) == (503, {"error": {"code": "names_not_hidden"}})


@pytest.mark.spec("CFG-047.d")
def test_someone_elses_chat_does_not_exist(rig: Rig, alex: TestClient, sam: TestClient) -> None:
    rig.model("laptop", {"reply": "Synthetic.", "tool_calls": [], "confidence": 0.9})
    rig.add("laptop")
    area = rig.instance.scopes.default_area().id
    alex.post(RECORDER, headers=HEADERS)
    chat = rig.instance.chat.send("sam", area, None, "synthetic question")
    list(rig.instance.chat.respond("sam", chat))
    [row] = sam.get(PRIVACY).json()["recorder"]["calls"]
    assert row["workload"] == "chat.respond"
    assert "synthetic question" in sam.get(f"{PRIVACY}/calls/{row['id']}").json()["input"]
    assert alex.get(PRIVACY).json()["recorder"]["calls"] == []
    for path in (row["id"], f"{row['id']}/hiding"):
        assert alex.get(f"{PRIVACY}/calls/{path}").status_code == 404


@pytest.mark.spec("CFG-048.a")
def test_the_numbers_per_task(rig: Rig, alex: TestClient) -> None:
    rig.model("online", summary(), summary(confidence=0.2), "not JSON")
    rig.add("online", "cloud", price_in="1.00", price_out="1.00")
    rig.call("test.summary", MESSAGE)
    rig.call("test.summary", MESSAGE)
    fail(rig)
    assert alex.get(PRIVACY).json()["tasks"] == [
        {
            "workload": "test.summary",
            "answers": 3,
            "unusable": 1,
            "unsure": 1,
            "median_ms": 5,
            "cost_micro": 360,
        }
    ]


def test_logged_out_nobody_looks(site: Site) -> None:
    assert site.client().get(f"{PRIVACY}/calls/x").status_code == 401
