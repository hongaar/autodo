"""What I may do, as data (AUT-012): the Back office's API for the setting and the kinds."""

from __future__ import annotations

from typing import Any

import pytest

from tests.integration.web.conftest import ORIGIN, Site


def put(client: Any, path: str, body: object) -> Any:
    return client.put(path, json=body, headers={"Origin": ORIGIN})


def kinds(app: Any) -> dict[str, dict[str, Any]]:
    answer = app.get("/api/office/may")
    assert answer.status_code == 200, answer.text
    return {k["id"]: k for k in answer.json()["kinds"]}


@pytest.mark.spec("AUT-012.a")
def test_the_answer(app: Any, site: Site) -> None:
    household = site.instance.scopes.add_scope("alex", "Household", None)
    site.instance.assistant.set_level("alex", household.id, "mail.move", "off")
    assert put(app, "/api/office/may/kinds/archive.file", {"level": "ask"}).status_code == 200
    answer = app.get("/api/office/may").json()
    assert answer["trust"] == "when_sure"
    found = {k["id"]: k for k in answer["kinds"]}
    filed = found["archive.file"]
    assert (filed["place"], filed["code"], filed["level"], filed["by_hand"]) == (
        "papers",
        "file_paper",
        "ask",
        True,
    )
    mailbox = found["mail.create_mailbox"]
    assert (mailbox["place"], mailbox["level"], mailbox["lock"], mailbox["reason"]) == (
        "mail",
        "ask",
        "always_ask",
        "cannot_undo",
    )
    assert found["mail.move"]["overrides"] == [{"area": household.id, "level": "off"}]
    never = found["money.pay"]
    assert (never["place"], never["level"], never["lock"]) == ("money", "never", "never")


@pytest.mark.spec("AUT-012.b")
def test_paying_cannot_be_switched_on(app: Any) -> None:
    before = kinds(app)
    for level in ("do", "ask"):
        refused = put(app, "/api/office/may/kinds/money.pay", {"level": level})
        assert refused.status_code == 409
        assert refused.json() == {"error": {"code": "locked"}}
    assert put(app, "/api/office/may/places/money", {"level": "do"}).status_code == 200
    assert kinds(app)["money.pay"] == before["money.pay"]
    locked = put(app, "/api/office/may/kinds/mail.create_mailbox", {"level": "do"})
    assert locked.json() == {"error": {"code": "locked"}}


def test_the_setting_and_a_reset(app: Any) -> None:
    assert put(app, "/api/office/may/trust", {"trust": "ask_first"}).status_code == 200
    assert kinds(app)["archive.file"]["level"] == "ask"
    assert put(app, "/api/office/may/kinds/archive.file", {"level": "do"}).status_code == 200
    reset = app.post("/api/office/may/reset", headers={"Origin": ORIGIN})
    assert reset.status_code == 200
    assert (kinds(app)["archive.file"]["level"], kinds(app)["archive.file"]["by_hand"]) == (
        "ask",
        False,
    )
    assert put(app, "/api/office/may/kinds/nothing.here", {"level": "do"}).status_code == 404
