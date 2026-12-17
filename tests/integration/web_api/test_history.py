"""What happened to an item (ACT-015 to ACT-017): its steps, newest first, and Put it back.

Synthetic only: example senders.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.core.jobs import JobStatus
from tests.fixtures.site import ORIGIN, make_site
from tests.fixtures.triage import MOVE, Triaged, triaged
from tests.integration.web_api.conftest import app_client, fake_build, log_in

H = {"Origin": ORIGIN}
NEWS = "Shop news <news@shop.example>"
OTHER = "Club news <letters@club.example>"


@pytest.fixture
def mail(tmp_path: Path) -> Iterator[tuple[Triaged, TestClient]]:
    with triaged(tmp_path) as t:
        site = make_site(t.instance, t.rig.claimed.clock)
        client = log_in(site, app_client(site, fake_build(tmp_path / "built")))
        t.add(tidy=False)
        yield t, client


def steps(client: TestClient, item: int) -> list[dict[str, Any]]:
    answer = client.get(f"/api/items/{item}/history")
    assert answer.status_code == 200, answer.text
    return answer.json()["steps"]


@pytest.mark.spec("ACT-015.a")
def test_a_mails_story(mail: tuple[Triaged, TestClient]) -> None:
    t, client = mail
    t.decisions["Spring sale"] = ("fyi", 0.9, "a newsletter")
    t.deliver("Spring sale", sender=NEWS)
    t.sweep()
    item = t.mail("Spring sale").item_id
    assert client.post(f"/api/mail/{item}/put-away", headers=H).status_code == 200
    story = steps(client, item)
    codes = [s["code"] for s in story]
    assert codes.index("mail.put_away") < codes.index("triaged") < codes.index("came")
    put = next(s for s in story if s["code"] == "mail.put_away")
    assert put["who"] == "alex"
    triage = next(s for s in story if s["code"] == "triaged")
    assert (triage["who"], triage["facts"]["category"], triage["reason"]) == (
        "autodo",
        "fyi",
        "a newsletter",
    )
    came = next(s for s in story if s["code"] == "came")
    assert came["facts"] == {"kind": "mail", "area": "Household"}
    assert [s["at"] for s in story] == sorted((s["at"] for s in story), reverse=True)
    assert client.get("/api/items/999999/history").status_code == 404


@pytest.mark.spec("ACT-016.a")
def test_learned_from_your_corrections(mail: tuple[Triaged, TestClient]) -> None:
    t, client = mail
    t.decisions["Summer sale"] = ("action", 0.9, "asks for a reply")
    t.deliver("Summer sale", sender=NEWS)
    t.sweep()
    t.instance.mail.set_category("alex", t.mail("Summer sale").item_id, "fyi")
    t.deliver("Autumn sale", sender=NEWS)
    t.deliver("Club letter", sender=OTHER)
    t.sweep()

    def learned(subject: str) -> int:
        story = steps(client, t.mail(subject).item_id)
        return next(s for s in story if s["code"] == "triaged")["learned"]

    assert learned("Autumn sale") == 1
    assert learned("Club letter") == 0


@pytest.mark.spec("ACT-017.a")
def test_put_back_and_back_again(tmp_path: Path) -> None:
    with triaged(tmp_path) as t:
        site = make_site(t.instance, t.rig.claimed.clock)
        client = log_in(site, app_client(site, fake_build(tmp_path / "built")))
        t.add()
        t.level(MOVE, "act_with_undo")
        t.decisions["Flash sale"] = ("noise", 0.9, "a sale")
        t.deliver("Flash sale", sender=NEWS)
        assert t.sweep()[0] is JobStatus.SUCCEEDED
        item = t.mail("Flash sale").item_id

        def moved() -> dict[str, Any]:
            return next(s for s in steps(client, item) if s["facts"].get("name") == "mail_move")

        def where() -> list[str]:
            return sorted(
                f.name for f in t.server.folders.values() if t.server.message(f.name, "Flash sale")
            )

        step = moved()
        assert (step["who"], step["how"], step["undo"]) == ("autodo", "own", "can")
        assert where() == ["Noise"]
        put = f"/api/items/{item}/history/{step['action']}"
        assert client.post(f"{put}/put-back", headers=H).status_code == 200
        assert moved()["undo"] == "done"
        assert where() == ["INBOX"]
        assert client.post(f"{put}/put-back", headers=H).status_code == 409
        assert client.post(f"{put}/undo", headers=H).status_code == 200
        assert moved()["undo"] == "can"
        assert where() == ["Noise"]
