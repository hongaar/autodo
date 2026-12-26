"""The Back office's API (platform/settings-ui, CFG-007 to CFG-015). Synthetic only: example.com
mailboxes, a FAKE bank account made at runtime, synthetic tools, a fake autodo.now."""

from __future__ import annotations

import dataclasses
import re
import secrets
import signal
import time
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, cast

import pytest
from fastapi.testclient import TestClient

from autodo.adapters.llm.fake import FakeFactory
from autodo.adapters.state import CloudSettings
from autodo.adapters.storage.google_drive import GoogleDrive
from autodo.adapters.web.api.contracts.office import ENDPOINTS
from autodo.adapters.web.api.contracts.today import Today
from autodo.adapters.web.app import create_web_app
from autodo.core import health as health_rules
from autodo.core.assistant.tools import Effect, Kind, Level, Place, Tool
from autodo.core.health import (
    GIB,
    CheckResult,
    HealthReport,
    SpaceReading,
    Status,
    StorageObservation,
)
from autodo.core.memory import update as mu
from autodo.core.scopes.modules import Module
from autodo.instance import Instance
from autodo.ports.assistant import State
from autodo.ports.cloud import CloudDriver
from autodo.ports.jobs import JobHistory, JobRun, JobStatus
from autodo.ports.lease import Standing
from autodo.ports.llm import Attempt, ModelInfo, ProviderError
from autodo.ports.scopes import MemorySummary
from tests.fixtures.cloud import FakeProton
from tests.fixtures.fake_drive import FakeGoogle
from tests.fixtures.instance import Clock, claim
from tests.fixtures.llm import stored_service
from tests.fixtures.releases import Network, feed, releases_json
from tests.fixtures.scopes import line
from tests.fixtures.sharing import connect_google
from tests.fixtures.site import ORIGIN, Site, make_site
from tests.fixtures.synthetic.assistant import EXAMPLE, TAG_SCHEMA, tag, untag
from tests.fixtures.synthetic.camt import Statement, camt053, fake_iban
from tests.fixtures.synthetic.identity import number
from tests.integration.web_api.conftest import app_client, fake_build, log_in

PLACES = Module(
    "example_places",
    "Synthetic tools with a place, for What I did.",
    tools=tuple(
        Tool(
            name,
            f"Synthetic {name}.",
            TAG_SCHEMA,
            Kind.ACT,
            tag,
            effect=Effect.INTERNAL,
            default_level=Level.ACT_WITH_UNDO,
            inverse=untag,
            describe=lambda c: {"title": f"item {c.inputs['item_id']}"},
            place=place,
        )
        for name, place in (
            ("mail.example_file", Place.MAIL),
            ("ledger.example_category", Place.MONEY),
        )
    ),
)
# Synthetic credentials, made at runtime so no secret-looking literal is in the source.
SECRET_KEY = "sk-test-" + secrets.token_hex(12)
MAIL_PASSWORD = secrets.token_urlsafe(9)


@pytest.fixture
def network() -> Network:
    return Network().serve(releases_json("0.9.2"))


@pytest.fixture
def site(tmp_path: Path, network: Network, monkeypatch: pytest.MonkeyPatch) -> Iterator[Site]:
    monkeypatch.setattr("autodo.__version__", "0.9.2")
    claimed = claim(
        tmp_path / "state",
        Clock(datetime(2026, 12, 9, 9, 0, tzinfo=UTC)),
        llm_factory=FakeFactory(),
        modules=(EXAMPLE, PLACES),
        release_feed=feed(network),
    )
    claimed.instance.close()
    instance = Instance(claimed.state, claimed.clock, claimed.instance.options)
    made = make_site(instance, claimed.clock, claimed.recovery_key)
    yield made
    instance.close()


def client(site: Site, tmp_path: Path) -> TestClient:
    return log_in(site, app_client(site, fake_build(tmp_path / "built")))


@pytest.fixture
def app(site: Site, tmp_path: Path) -> TestClient:
    return client(site, tmp_path)


def household(site: Site) -> int:
    found = site.instance.scopes.areas()
    return found[0].id if found else site.instance.scopes.add_scope("alex", "Household").id


def item(site: Site, area: int, title: str = "A synthetic letter") -> int:
    return site.instance.scopes.add_item("user:alex", area, "document", title, "user")


def act(
    site: Site, tool: str, area: int, *, asked: bool = False, reason: str = "A synthetic reason"
) -> int:
    """An action autodo applied, on its own or after a user said yes."""
    assistant = site.instance.assistant
    assistant.set_level("alex", area, tool, "suggest" if asked else "act_with_undo")
    done = assistant.request(tool, area, {"item_id": item(site, area), "tag": "x"}, reason)
    assert done.action_id is not None
    if asked:
        assistant.approve("alex", done.action_id)
    assert assistant.action(done.action_id).state is State.APPLIED
    return done.action_id


def post(app: TestClient, path: str, body: object = None) -> Any:
    return app.post(path, json=body, headers={"Origin": ORIGIN})


def put(app: TestClient, path: str, body: object) -> Any:
    return app.put(path, json=body, headers={"Origin": ORIGIN})


def mailbox(site: Site, name: str, area: int, state: str) -> int:
    made = site.instance.mail.add_connection(
        "alex", name, "imap.example.com", "993", "tls", name, MAIL_PASSWORD, str(area), False
    )
    with site.instance.store.session() as session:
        session.record_mail_sweep(made.id, site.clock(), state, None)
    return made.id


def lines(answer: dict[str, Any]) -> list[dict[str, Any]]:
    return [line for day in answer["days"] for line in day["lines"]]


# ── CFG-007 the home ─────────────────────────────────────────────────────────────
@pytest.mark.spec("CFG-007.a")
def test_state_at_a_glance(site: Site, app: TestClient) -> None:
    area = household(site)
    for _ in range(38):
        act(site, "example.tag", area)
    mailbox(site, "alex@example.com", area, "reachable")
    mailbox(site, "studio@example.com", area, "login failed")
    home = app.get("/api/office").json()
    assert home["did"] == {"since_yesterday": 38, "put_back": 0}
    assert home["connections"]["mailboxes"] == 2
    assert home["connections"]["needs_you"] == 1


@pytest.mark.spec("CFG-007.a")
def test_home_with_no_area_yet(site: Site, app: TestClient) -> None:
    [first] = site.instance.scopes.areas()
    with site.instance.store.session() as session:
        session.remove_scope(first.id)
    answer = app.get("/api/office")
    assert answer.status_code == 200
    assert answer.json()["areas"] == {"names": [], "default": None}
    site.instance.scopes.add_scope("alex", "Studio")
    assert app.get("/api/office").json()["areas"] == {"names": ["Studio"], "default": "Studio"}


# ── CFG-008 What I did ───────────────────────────────────────────────────────────
@pytest.mark.spec("CFG-008.a")
def test_filtering_by_place_and_how(site: Site, app: TestClient) -> None:
    area = household(site)
    for _ in range(3):
        act(site, "mail.example_file", area)
    asked = act(site, "mail.example_file", area, asked=True)
    for _ in range(2):
        act(site, "ledger.example_category", area)
    assert len(lines(app.get("/api/office/did").json())) == 6
    assert len(lines(app.get("/api/office/did?place=mail").json())) == 4
    assert len(lines(app.get("/api/office/did?place=money").json())) == 2
    found = lines(app.get("/api/office/did?place=mail&how=after_asking").json())
    assert [(x["id"], x["how"], x["place"]) for x in found] == [
        (str(asked), "after_asking", "mail")
    ]


@pytest.mark.spec("CFG-008.b")
def test_why_and_put_it_back(site: Site, app: TestClient) -> None:
    action = act(site, "example.tag", household(site), reason="A rule you confirmed")
    [line] = lines(app.get("/api/office/did").json())
    assert (line["why"], line["undo"]) == ("A rule you confirmed", "can")
    assert post(app, f"/api/office/did/{action}/put-back").status_code == 200
    done = site.instance.assistant.action(action)
    assert done.state is State.UNDONE and done.undone_by == "user:alex"
    [line] = lines(app.get("/api/office/did").json())
    assert line["undo"] == "done"
    assert post(app, f"/api/office/did/{action}/undo").status_code == 200
    assert site.instance.assistant.tools.get("example.tag") is not None


@pytest.mark.spec("CFG-008.c")
def test_nothing_to_put_back(site: Site, app: TestClient) -> None:
    area = household(site)
    assistant = site.instance.assistant
    done = assistant.request("example.send", area, {"to": "someone"}, "A synthetic message")
    assert done.action_id is not None
    assistant.approve("alex", done.action_id)
    [line] = lines(app.get("/api/office/did").json())
    assert line["undo"] == "never"
    refused = post(app, f"/api/office/did/{done.action_id}/put-back")
    assert refused.status_code == 409
    assert refused.json() == {"error": {"code": "cannot_undo"}}
    assert assistant.action(done.action_id).state is State.APPLIED


# ── CFG-010 What I know ──────────────────────────────────────────────────────────
def learned_rule(site: Site, area: int, text: str) -> int:
    with site.instance.store.session() as session:
        proposal = session.add_proposal(
            area, mu.ADD_RULE, None, text, "you did this 4 times", (), 900, "call-1", 0,
            site.instance.attribution("assistant"),
        )  # fmt: skip
    site.instance.assistant.set_level("alex", area, "memory.change", "suggest")
    site.instance.scopes.accept("alex", proposal)
    with site.instance.store.session() as session:
        found = session.get_proposal(proposal)
    assert found is not None and found.action_id is not None
    return found.action_id


@pytest.mark.spec("CFG-010.a", "MEM-014.a")
def test_where_it_comes_from(site: Site, app: TestClient) -> None:
    area = household(site)
    told = site.instance.scopes.add_fact("alex", area, "The bins go out on Tuesday")
    action = learned_rule(site, area, "Mail from the school gets a card on Today")
    paper = item(site, area, "Eneco, contract 2026")
    with site.instance.store.session() as session:
        at = site.instance.attribution("user:alex")
        fact = session.add_item(area, "fact", "contract", f"document:{paper}", "user:alex", at)
        session.add_fact(
            fact, "The energy contract ends on 31 December 2026", 1000, False, None, at
        )
    know = app.get("/api/office/know").json()
    facts = {x["id"]: x["source"] for x in know["facts"]}
    assert facts[str(told)]["kind"] == "you"
    assert facts[str(fact)] | {"at": None} == {
        "kind": "paper", "ref": str(paper), "title": "Eneco, contract 2026", "at": None,
    }  # fmt: skip
    [rule] = know["rules"]
    assert (rule["source"]["kind"], rule["source"]["ref"]) == ("learned", str(action))


@pytest.mark.spec("MEM-014.d")
def test_all_areas_name_their_areas(site: Site, app: TestClient) -> None:
    home = household(site)
    garden = site.instance.scopes.add_scope("alex", "Garden").id
    site.instance.scopes.add_fact("alex", home, "Bin day is Tuesday")
    site.instance.scopes.add_fact("alex", garden, "Plot 12 is ours")
    site.instance.choose_area("alex", None)
    rows = {(x["text"], x["area"]) for x in app.get("/api/office/know").json()["facts"]}
    assert rows == {("Bin day is Tuesday", home), ("Plot 12 is ours", garden)}
    alone = app.get(f"/api/office/know?area={home}").json()["facts"]
    assert [x["text"] for x in alone] == ["Bin day is Tuesday"]


@pytest.mark.spec("MEM-014.e")
def test_facts_grouped_by_subject(site: Site, app: TestClient) -> None:
    home = household(site)
    site.instance.scopes.add_fact("alex", home, "Bin day is Tuesday")
    car = site.instance.subjects.create("user:alex", home, "Family car", "car")
    assert car
    site.instance.subjects.add_fact("alex", car, "Winter tyres in the shed")
    know = app.get(f"/api/office/know?area={home}").json()
    assert [x["text"] for x in know["facts"]] == ["Bin day is Tuesday"]
    (subject,) = know["subjects"]
    assert (subject["name"], subject["facts"]) == ("Family car", ["Winter tyres in the shed"])


@pytest.mark.spec("CFG-035.a")
def test_changing_a_fact(site: Site, app: TestClient) -> None:
    home = household(site)
    business = site.instance.scopes.add_scope("alex", "Business").id
    fact = site.instance.scopes.add_fact("alex", home, "The spare key is with the neighbours")
    text = "The spare key is with the neighbours at number 12"
    changed = post(app, f"/api/office/know/{fact}", {"text": text, "area": business})
    assert changed.status_code == 200
    assert (changed.json()["text"], changed.json()["area"]) == (text, business)
    site.instance.choose_area("alex", None)
    rows = {(x["text"], x["area"]) for x in app.get("/api/office/know").json()["facts"]}
    assert rows == {(text, business)}
    lines = audit(site)
    assert any(x.startswith("fact.changed") and "at number 12" in x for x in lines)
    assert any(x.startswith("item.moved") for x in lines)


def _summary(site: Site, area: int, facts: int, rules: int) -> list[int]:
    scopes = site.instance.scopes
    made = [scopes.add_fact("alex", area, f"Synthetic fact {n:02d}") for n in range(facts)]
    made += [scopes.add_rule("alex", area, f"Synthetic rule {n:02d}") for n in range(rules)]
    with site.instance.store.session() as session:
        session.set_summary(
            MemorySummary(
                area, "A synthetic household in short.", tuple(made), site.instance.clock()
            )
        )
    return made


@pytest.mark.spec("CFG-044.a")
def test_the_summary_and_its_sources(site: Site, app: TestClient) -> None:
    home = household(site)
    _summary(site, home, 42, 7)
    [summary] = app.get(f"/api/office/know?area={home}").json()["summaries"]
    assert (summary["area"], summary["text"]) == (home, "A synthetic household in short.")
    assert (summary["facts"], summary["rules"]) == (42, 7)
    assert len(summary["items"]) == 49
    assert {"kind": "rule", "text": "Synthetic rule 00"} in summary["items"]


@pytest.mark.spec("CFG-044.b")
def test_no_current_summary_no_row(site: Site, app: TestClient) -> None:
    home = household(site)
    made = _summary(site, home, 3, 0)
    clock = site.instance.clock
    assert isinstance(clock, Clock)
    clock.advance(minutes=1)
    assert post(app, f"/api/office/know/{made[0]}/forget").status_code == 200
    assert app.get(f"/api/office/know?area={home}").json()["summaries"] == []


@pytest.mark.spec("CFG-035.b")
def test_learned_examples_among_the_rules(site: Site, app: TestClient) -> None:
    home = household(site)
    mail = item(site, home, "Sale ends tonight")
    data = {"mail": {"from": "news@shop.example", "subject": "Sale ends tonight"}}
    tuning = site.instance.tuning
    site.instance.assistant  # noqa: B018 - registers the mail workloads' tuning
    tuning.remember("user:alex", home, "mail.extract_actions", mail, data, "None")
    [row] = app.get(f"/api/office/know?area={home}").json()["rules"]
    assert (row["kind"], row["source"]["kind"]) == ("example", "did")
    assert row["example"] == {
        "workload": "mail.extract_actions", "sender": "news@shop.example",
        "subject": "Sale ends tonight", "value": "None",
    }  # fmt: skip
    assert (
        post(app, f"/api/office/know/{row['id']}", {"text": "x", "area": home}).status_code == 404
    )
    assert post(app, f"/api/office/know/{row['id']}/forget").status_code == 200
    assert app.get(f"/api/office/know?area={home}").json()["rules"] == []
    assert post(app, f"/api/office/know/{row['id']}/undo").status_code == 200
    assert [r["id"] for r in app.get(f"/api/office/know?area={home}").json()["rules"]] == [
        row["id"]
    ]


def person(site: Site, area: int, name: str, kind: str = "person") -> int:
    made = site.instance.subjects.create("user:alex", area, name, kind)
    assert made
    return made


@pytest.mark.spec("CFG-036.a")
def test_same_as_and_undo(site: Site, app: TestClient) -> None:
    home = household(site)
    noor = person(site, home, "Noor")
    visser = person(site, home, "Noor Visser")
    site.instance.subjects.add_fact("alex", visser, "Plays the cello")
    done = post(app, f"/api/office/know/subjects/{visser}/same", {"into": str(noor)})
    assert done.status_code == 200
    page = site.instance.subjects.subject_page(noor)
    assert [f.text for f in page.facts] == ["Plays the cello"]
    assert site.instance.subjects.subject(visser).merged_into == noor
    action = done.json()["action"]
    assert post(app, f"/api/office/know/actions/{action}/undo").status_code == 200
    assert [f.text for f in site.instance.subjects.subject_page(visser).facts] == [
        "Plays the cello"
    ]
    names = {s["name"] for s in app.get(f"/api/office/know?area={home}").json()["subjects"]}
    assert names >= {"Noor", "Noor Visser"}


@pytest.mark.spec("CFG-036.b")
def test_moving_a_person_or_thing(site: Site, app: TestClient) -> None:
    home = household(site)
    business = site.instance.scopes.add_scope("alex", "Business").id
    car = person(site, home, "Family car", "car")
    fact = site.instance.subjects.add_fact("alex", car, "Winter tyres in the shed")
    moved = post(app, f"/api/office/know/subjects/{car}/move", {"area": business})
    assert moved.status_code == 200
    [row] = app.get(f"/api/office/know?area={business}").json()["subjects"]
    assert (row["name"], row["area"], row["facts"]) == (
        "Family car", business, ["Winter tyres in the shed"],
    )  # fmt: skip
    assert site.instance.scopes.item(fact).scope_id == business


@pytest.mark.spec("CFG-036.c")
def test_maybe_the_same(site: Site, app: TestClient) -> None:
    home = household(site)
    noor = person(site, home, "Noor")
    site.instance.assistant.set_level("alex", home, "subject.create", "act")
    twin = site.instance.subjects.create("assistant", home, "noor", "person", [], "Named.")
    assert twin is not None and twin != noor
    rows = {s["id"]: s for s in app.get(f"/api/office/know?area={home}").json()["subjects"]}
    assert rows[str(twin)]["maybe_same"] == {"id": str(noor), "name": "Noor"}
    assert rows[str(noor)]["maybe_same"] is None
    apart = post(app, f"/api/office/know/subjects/{twin}/not-same")
    assert apart.json() == {"other": str(noor)}
    rows = {s["id"]: s for s in app.get(f"/api/office/know?area={home}").json()["subjects"]}
    assert rows[str(twin)]["maybe_same"] is None and str(noor) in rows
    back = post(app, f"/api/office/know/subjects/{twin}/not-same/undo", {"into": str(noor)})
    assert back.status_code == 200
    assert site.instance.subjects.subject(twin).possible_duplicate_of == noor


@pytest.mark.spec("CFG-010.b")
def test_forget_and_undo(site: Site, app: TestClient) -> None:
    area = household(site)
    fact = site.instance.scopes.add_fact("alex", area, "Swimming lessons are on Wednesday")
    assert post(app, f"/api/office/know/{fact}/forget").status_code == 200
    assert app.get("/api/office/know").json()["facts"] == []
    assert "Swimming" not in site.instance.scopes.context(area).text
    assert post(app, f"/api/office/know/{fact}/undo").status_code == 200
    [back] = app.get("/api/office/know").json()["facts"]
    assert back["text"] == "Swimming lessons are on Wednesday"
    with site.instance.store.session() as session:
        events = [e.code for e in session.list_events(0, 20)]
    assert "fact.deleted" in events and "fact.restored" in events


@pytest.mark.spec("CFG-010.c")
def test_telling_autodo_something(site: Site, app: TestClient) -> None:
    area = household(site)
    site.instance.choose_area("alex", area)
    made = post(app, f"/api/office/know?area={area}", {"text": "The bins go out on Tuesday"})
    assert made.status_code == 200
    assert (made.json()["text"], made.json()["source"]["kind"], made.json()["area"]) == (
        "The bins go out on Tuesday", "you", area,
    )  # fmt: skip
    [first, *_] = app.get("/api/office/know").json()["facts"]
    assert first["id"] == made.json()["id"]
    assert site.instance.scopes.item(int(first["id"])).source == "user"


@pytest.mark.spec("CFG-010.d")
def test_remembering_in_all_areas_goes_to_the_default_area(site: Site, app: TestClient) -> None:
    household(site)
    site.instance.scopes.add_scope("alex", "Business")
    made = post(app, "/api/office/know", {"text": "The bins go out on Tuesday"})
    assert made.status_code == 200
    assert made.json()["area"] == site.instance.scopes.default_area().id


# ── CFG-011 Connections ──────────────────────────────────────────────────────────
@pytest.mark.spec("CFG-011.a")
def test_a_mailbox_that_needs_you(site: Site, app: TestClient) -> None:
    area = household(site)
    mailbox(site, "alex@example.com", area, "reachable")
    mailbox(site, "studio@example.com", area, "login failed")
    rows = {m["name"]: m for m in app.get("/api/office/connections").json()["mailboxes"]}
    assert (rows["studio@example.com"]["state"], rows["studio@example.com"]["action"]) == (
        "needs_you", "sign_in",
    )  # fmt: skip
    assert (rows["alex@example.com"]["state"], rows["alex@example.com"]["action"]) == ("fine", None)


@pytest.mark.spec("CFG-011.c", "STO-004.b")
def test_papers_and_backups(site: Site, app: TestClient) -> None:
    site.instance.set_cloud(CloudSettings("google_drive", "alex@example.com"))
    site.instance.cloud.credentials_file.parent.mkdir(parents=True, exist_ok=True)
    site.instance.cloud.credentials_file.write_bytes(b"synthetic")
    three = datetime(2026, 12, 9, 3, 0, tzinfo=UTC)
    with site.instance.store.session() as session:
        run = session.start_job_run("sync", "job:sync", site.instance.instance_id, None, three)
        session.finish_job_run(run, JobStatus.SUCCEEDED, "synced", three)
    storage = app.get("/api/office/connections").json()["storage"]
    assert storage["where"] == "cloud" and storage["cloud"] == site.instance.cloud.label()
    assert storage["services"] == [
        {
            "id": "google_drive",
            "label": "Google Drive",
            "account": "alex@example.com",
            "papers_folder": "autodo papers",
            "backup_folder": f"autodo-{site.instance.keys.vault_id}",
            "inbox": False,
        }
    ]
    assert storage["backup"] == "google_drive"
    assert storage["backup_at"].startswith("2026-12-09T03:00")
    assert (storage["state"], storage["action"]) == ("fine", "make_backup")
    assert post(app, "/api/office/connections/backup").status_code == 200


@pytest.mark.spec("STO-018.a", "STO-004.b")
def test_kept_on_this_computer_only(app: TestClient) -> None:
    storage = app.get("/api/office/connections").json()["storage"]
    assert storage == {
        "where": "this_computer", "cloud": None, "backup_at": None, "state": "needs_you",
        "action": "connect", "services": [], "backup": None,
        "papers": {
            "place": "nowhere", "folder": None, "inbox": None, "here": False, "choices": [],
        },
        "sharing": None,
    }  # fmt: skip


@pytest.mark.spec("ARC-016.a", "STO-017.c")
def test_where_papers_are_kept(site: Site, app: TestClient) -> None:
    connect_google(site.instance)
    papers = app.get("/api/office/connections").json()["storage"]["papers"]
    assert (papers["place"], papers["choices"]) == ("nowhere", ["google_drive"])
    unconfirmed = put(app, "/api/office/connections/storage/papers", {"place": "google_drive"})
    assert unconfirmed.status_code == 422
    assert unconfirmed.json()["error"]["code"] == "confirm_unencrypted"
    unknown = put(app, "/api/office/connections/storage/papers", {"place": "proton_drive"})
    assert unknown.status_code == 422 and unknown.json()["error"]["code"] == "unknown"
    body = {"place": "google_drive", "confirm": True}
    assert put(app, "/api/office/connections/storage/papers", body).is_success
    papers = app.get("/api/office/connections").json()["storage"]["papers"]
    found = (papers["place"], papers["folder"], papers["inbox"])
    assert found == ("google_drive", "autodo papers", None)
    renamed = put(app, "/api/office/connections/storage/google_drive/folder", {"name": "Papers"})
    assert renamed.is_success
    storage = app.get("/api/office/connections").json()["storage"]
    assert storage["papers"]["folder"] == "Papers"
    assert storage["services"][0]["papers_folder"] == "Papers"
    bad = put(app, "/api/office/connections/storage/google_drive/folder", {"name": "a//b"})
    assert bad.status_code == 422 and bad.json()["error"]["code"] == "invalid"
    inside = put(app, "/api/office/connections/storage/google_drive/folder", {"name": "Papers/x"})
    assert inside.status_code == 422 and inside.json()["error"]["code"] == "inside"
    nested = {"name": "Backups/autodo"}
    moved = put(app, "/api/office/connections/storage/google_drive/backup_folder", nested)
    assert moved.is_success
    storage = app.get("/api/office/connections").json()["storage"]
    assert storage["services"][0]["backup_folder"] == "Backups/autodo"
    gone = put(app, "/api/office/connections/storage/proton_drive/folder", {"name": "Papers"})
    assert gone.status_code == 404


@pytest.mark.spec("STO-018.c")
def test_keeping_a_copy_in_the_cloud_from_connections(site: Site, app: TestClient) -> None:
    found = app.get("/api/office/connections/storage").json()
    assert found["connected"] is False and found["pending"] is None
    assert {d["id"] for d in found["drivers"]} >= {"google_drive"}
    assert post(app, "/api/office/connections/storage", {"driver": "google_drive"}).is_success
    waiting = app.get("/api/office/connections/storage").json()
    for _ in range(400):
        if waiting["connected"]:
            break
        if not waiting["connecting"]:
            assert waiting["pending"]["code"] == "ABCD-EFGH"
        time.sleep(0.025)
        waiting = app.get("/api/office/connections/storage").json()
    assert waiting["connected"] and waiting["pending"] is None
    assert [(d["id"], d["label"]) for d in waiting["services"]] == [
        ("google_drive", "Google Drive")
    ]
    assert waiting["backup"] == "google_drive"
    for _ in range(400):  # the first copy runs as a job
        history = site.instance.histories().get("sync")
        if history is not None and history.last_success is not None:
            break
        time.sleep(0.025)
    storage = app.get("/api/office/connections").json()["storage"]
    found = (storage["where"], storage["cloud"], storage["state"], storage["backup"])
    assert found == ("cloud", "Google Drive", "fine", "google_drive")
    history = site.instance.histories().get("sync")
    assert history is not None and history.last_success is not None
    again = post(app, "/api/office/connections/storage", {"driver": "google_drive"})
    assert again.status_code == 409


@pytest.mark.spec("CFG-011.h")
def test_a_copy_that_failed(site: Site, app: TestClient) -> None:
    connect_cloud(site)
    record(site, "sync", JobStatus.FAILED, "Google Drive answered 503")
    storage = app.get("/api/office/connections").json()["storage"]
    assert (storage["state"], storage["action"]) == ("needs_you", "try_again")
    assert post(app, "/api/office/connections/backup").status_code == 200


def summaries(site: Site) -> list[str]:
    with site.instance.store.session() as session:
        return [line(e) for e in session.list_events(0, 20)]


def secret_free(secret: str, answer: str) -> bool:
    return not any(secret[i : i + 6] in answer for i in range(len(secret) - 5))


@pytest.mark.spec("CFG-011.e")
def test_changing_a_mailbox(site: Site, app: TestClient) -> None:
    made = mailbox(site, "studio@example.com", household(site), "reachable")
    found = app.get(f"/api/office/connections/mail:{made}")
    assert found.status_code == 200 and secret_free(MAIL_PASSWORD, found.text)
    assert {k: found.json()[k] for k in ("name", "host", "port", "username")} == {
        "name": "studio@example.com", "host": "imap.example.com", "port": 993,
        "username": "studio@example.com",
    }  # fmt: skip
    changed = put(app, f"/api/office/connections/mail:{made}", {
        "name": "studio@example.com", "host": "mail.example.com", "port": 993,
        "username": "studio@example.com", "password": "",
    })  # fmt: skip
    assert changed.status_code == 200, changed.text
    assert changed.json()["state"] in ("fine", "needs_you")
    record_ = site.instance.mail.connection(made)
    assert (record_.host, record_.password) == ("mail.example.com", MAIL_PASSWORD)
    assert any(s.startswith("mailbox.changed name=studio@example.com") for s in summaries(site))


@pytest.mark.spec("CFG-011.f")
def test_changing_an_ai_key(site: Site, app: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    factory = FakeFactory()
    factory.lists["Anthropic"] = [ModelInfo("model-a", "Model A")]
    monkeypatch.setattr(site.instance.llm, "factory", factory)
    service = stored_service(
        site.instance, "Anthropic", "https://api.anthropic.com", SECRET_KEY, kind="anthropic"
    )
    new_key = SECRET_KEY[::-1]
    changed = put(app, f"/api/office/connections/ai/ai:{service.id}/key", {"api_key": new_key})
    assert changed.status_code == 200, changed.text
    found = app.get(f"/api/office/connections/ai/ai:{service.id}")
    listed = app.get("/api/office/connections")
    for answer in (changed.text, found.text, listed.text):
        assert secret_free(SECRET_KEY, answer) and secret_free(new_key, answer)
    assert site.instance.llm.service(service.id).api_key == new_key
    assert any(s.startswith("ai.changed") and "key=new" in s for s in summaries(site))


@pytest.mark.spec("CFG-011.f")
def test_a_refused_key_keeps_the_old_one(
    site: Site, app: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    factory = FakeFactory()
    factory.lists["Anthropic"] = ProviderError("the service refused the key (HTTP 401)", status=401)
    monkeypatch.setattr(site.instance.llm, "factory", factory)
    service = stored_service(
        site.instance, "Anthropic", "https://api.anthropic.com", SECRET_KEY, kind="anthropic"
    )
    refused = put(app, f"/api/office/connections/ai/ai:{service.id}/key", {"api_key": "sk-wrong"})
    assert refused.status_code == 422
    assert site.instance.llm.service(service.id).api_key == SECRET_KEY


@pytest.mark.spec("CFG-011.d")
def test_the_bank(site: Site, app: TestClient) -> None:
    area = household(site)
    iban = fake_iban()
    statement = Statement(iban=iban, id="2026-12", start="2026-12-01", end="2026-12-08")
    site.instance.ledger.upload("alex", area, "statement.xml", camt053(statement))
    [bank] = app.get("/api/office/connections").json()["banks"]
    assert bank["last4"] == iban[-4:] and bank["last_statement"] == "2026-12-08"
    assert iban not in app.get("/api/office/connections").text


# ── CFG-012 Privacy ──────────────────────────────────────────────────────────────
def attempt(site: Site, workload: str, cost: int, masked: int = 0) -> Attempt:
    return Attempt(
        "call-1", workload, 1, "online", "api.example.com", "model-a", "accepted", True, None, 10,
        100, 20, cost, True, ("subject", "body"), "0" * 64, True, "assistant",
        site.instance.instance_id, site.clock(), masked,
    )  # fmt: skip


@pytest.mark.spec("CFG-012.a")
def test_cost_against_the_limit(site: Site, app: TestClient) -> None:
    llm = site.instance.llm
    site.instance.setting_store.set("alex", "ai.monthly_limit", "10.00")
    with site.instance.store.session() as session:
        session.add_attempts([attempt(site, "mail.triage", 3_120_000)])
    found = app.get("/api/office/privacy").json()
    assert found["spent"] == {"minor": 312, "currency": llm.currency()}
    assert found["limit"] == {"minor": 1000, "currency": llm.currency()}


@pytest.mark.spec("CFG-012.b")
def test_the_masking_switch(site: Site, app: TestClient) -> None:
    service = stored_service(
        site.instance,
        "online",
        "https://api.example.com/v1",
        "sk-x",
        (ModelInfo("model-a", "model-a"),),
    )
    site.instance.llm.choose_model("alex", service.id, "model-a")
    found = app.get("/api/office/privacy").json()
    assert (found["online"], found["model"], found["hide_names"]) == (True, "model-a", True)
    assert put(app, "/api/office/connections/ai/hide-names", {"on": False}).status_code == 200
    assert app.get("/api/office/privacy").json()["hide_names"] is False
    assert not site.instance.llm.hide_names()
    assert any("key=ai.hide_names" in s for s in summaries(site))


@pytest.mark.spec("CFG-012.c")
def test_what_was_sent_without_the_text(site: Site, app: TestClient) -> None:
    with site.instance.store.session() as session:
        session.add_attempts([attempt(site, "mail.summarise", 10, masked=6)])
    [sent] = app.get("/api/office/privacy").json()["sent"]
    assert sent | {"at": None} == {
        "id": "call-1", "at": None, "workload": "mail.summarise",
        "fields": ["subject", "body"], "masked": 6,
    }  # fmt: skip


# ── CFG-013 This installation ────────────────────────────────────────────────────────
@pytest.mark.spec("CFG-013.a", "REL-019.d")
def test_check_now(site: Site, app: TestClient, network: Network) -> None:
    site.instance.release_check.set_enabled("alex", True)
    before = len(network.requests)
    checked = post(app, "/api/office/installation/check")
    assert checked.status_code == 200
    assert len(network.requests) == before + 1
    version = checked.json()
    assert (version["running"], version["newer"], version["failed"]) == ("0.9.2", None, False)
    assert version["checked_at"] is not None
    latest = site.instance.histories()["release-check"].latest
    assert latest is not None and latest.status is JobStatus.SUCCEEDED
    assert latest.started_by == "user:alex"


@pytest.mark.spec("CFG-013.b")
def test_no_check_while_it_is_off(site: Site, app: TestClient, network: Network) -> None:
    site.instance.release_check.set_enabled("alex", False)
    version = app.get("/api/office/installation").json()["version"]
    assert version["check"] is False
    refused = post(app, "/api/office/installation/check")
    assert refused.json() == {"error": {"code": "check_off"}}
    assert network.requests == []


def sync_run(at: datetime) -> JobRun:
    return JobRun(1, "sync", "job:sync", "1" * 32, None, at, at, JobStatus.SUCCEEDED, "")


def failed_run(job: str) -> JobRun:
    at = datetime(2026, 12, 1, tzinfo=UTC)
    return JobRun(1, job, f"job:{job}", "1" * 32, None, at, at, JobStatus.FAILED, "synthetic")


def storage_ok() -> CheckResult:
    return health_rules.storage(StorageObservation("local_dir", "/state", Standing("single")))


def low_disk(status: Status) -> CheckResult:
    """A ``disk-space`` result in ``status``."""
    free = {Status.OK: 500, Status.WARN: 5}.get(status, 1)
    return health_rules.disk_space([SpaceReading(Path("/state"), free * GIB, 1000 * GIB)])


@pytest.mark.spec("CFG-013.c", "LNG-002.e")
def test_health_as_codes_and_facts(site: Site, tmp_path: Path) -> None:
    stale = site.clock() - timedelta(hours=50)
    results = (
        health_rules.disk_space([SpaceReading(Path("/state"), 41 * GIB, 100 * GIB)]),
        health_rules.cloud_storage(True, {"sync": JobHistory(None, sync_run(stale))}, site.clock()),
        health_rules.jobs({}),
    )
    site.health = lambda: HealthReport(results, site.clock())
    health = client(site, tmp_path).get("/api/office/installation/health").json()["health"]
    at = stale.isoformat().replace("+00:00", "Z")
    assert health[0] == {
        "check": "cloud-storage", "state": "needs_you",
        "says": [{"code": "cloud.stale", "facts": {"hours": 50}, "at": at}],
        "fixes": ["sync.start"],
    }  # fmt: skip
    assert health[1]["says"] == [
        {
            "code": "space.free",
            "facts": {"path": "/state", "free": 41 * GIB, "percent": 41},
            "at": None,
        }
    ]
    assert {h["state"] for h in health[1:]} == {"fine"}
    assert "GiB" not in str(health) and "sync" not in str(health[0]["says"])


@pytest.mark.spec("REL-001.a")
def test_this_computer_shows_the_version(app: TestClient) -> None:
    assert app.get("/api/office/installation").json()["version"]["running"] == "0.9.2"


@pytest.mark.spec("REL-022.a", "REL-022.b")
def test_the_newer_version_is_named(site: Site, app: TestClient, network: Network) -> None:
    network.serve(releases_json("1.2.0"))
    site.instance.release_check.set_enabled("alex", True)
    assert post(app, "/api/office/installation/check").json()["newer"] == "1.2.0"
    assert app.get("/api/office/installation").json()["version"]["newer"] == "1.2.0"
    assert put(app, "/api/settings/updates.release_check", {"value": False}).status_code == 200
    assert app.get("/api/office/installation").json()["version"]["newer"] is None


@pytest.mark.spec("HLT-012.a")
def test_every_check_in_this_computer(site: Site, tmp_path: Path) -> None:
    results = (
        storage_ok(),
        health_rules.jobs({"inbox-sweep": JobHistory(failed_run("inbox-sweep"), None)}),
        low_disk(Status.FAIL),
    )
    site.health = lambda: HealthReport(results, site.clock())
    health = client(site, tmp_path).get("/api/office/installation/health").json()["health"]
    assert [(h["check"], h["state"], [s["code"] for s in h["says"]]) for h in health] == [
        ("disk-space", "needs_you", ["space.free"]),
        ("jobs", "needs_you", ["jobs.failed"]),
        ("storage", "fine", ["storage.where", "lease.single"]),
    ]


def problems(app: TestClient) -> dict[str, str | None]:
    cards = app.get("/api/today").json()["cards"]
    return {c["id"]: c["fix"] for c in cards if c["problem"]}


@pytest.mark.spec("HLT-012.b")
def test_a_failing_check_on_today(site: Site, tmp_path: Path) -> None:
    failing = [Status.FAIL]

    def report() -> HealthReport:
        return HealthReport((storage_ok(), low_disk(failing[0])), site.clock())

    site.health = report
    assert problems(client(site, tmp_path)) == {"problem:check:disk-space": "installation"}
    failing[0] = Status.OK
    assert problems(client(site, tmp_path)) == {}


@pytest.mark.spec("HLT-012.c")
def test_no_health_before_login(site: Site, tmp_path: Path) -> None:
    site.health = lambda: HealthReport((low_disk(Status.FAIL),), site.clock())
    anonymous = app_client(site, fake_build(tmp_path / "built"))
    for path in ("/api/office/installation", "/api/office/installation/health", "/api/today"):
        answer = anonymous.get(path)
        assert (
            answer.status_code == 401 and "space" not in answer.text and "health" not in answer.text
        )


@pytest.mark.spec("HLT-014.a")
def test_this_computer_answers_without_the_checks(site: Site, tmp_path: Path) -> None:
    ran: list[datetime] = []

    def report() -> HealthReport:
        ran.append(site.clock())
        return HealthReport((storage_ok(),), site.clock())

    site.health = report
    app = client(site, tmp_path)
    at_login = len(ran)  # the checks the unlock started (HLT-014.c)
    computer = app.get("/api/office/installation").json()
    assert computer["name"] and computer["logins"] and "health" not in computer
    assert len(ran) == at_login
    assert [h["check"] for h in app.get("/api/office/installation/health").json()["health"]] == [
        "storage"
    ]
    assert len(ran) == at_login + 1


@pytest.mark.spec("HLT-014.b")
def test_today_answers_from_the_latest_report(site: Site, tmp_path: Path) -> None:
    disk = [Status.OK]
    ran: list[datetime] = []
    later: list[Callable[[], object]] = []

    def report() -> HealthReport:
        ran.append(site.clock())
        return HealthReport((low_disk(disk[0]),), site.clock())

    site.health = report
    context = dataclasses.replace(site.context(), start_job=later.append)
    app = log_in(
        site, TestClient(create_web_app(context), base_url=ORIGIN, client=("127.0.0.1", 1))
    )
    later.pop()()  # the first checks, started at the unlock
    assert len(ran) == 1
    site.clock.advance(minutes=10)
    disk[0] = Status.FAIL
    assert problems(app) == {}  # the report of 10 minutes ago answers
    assert len(ran) == 1 and len(later) == 1  # the checks wait for the background
    assert problems(app) == {}  # and run there once, not once per ask
    assert len(later) == 1
    later.pop()()
    assert problems(app) == {"problem:check:disk-space": "installation"}


@pytest.mark.spec("HLT-014.c")
def test_today_right_after_login(site: Site, tmp_path: Path) -> None:
    ran: list[datetime] = []
    later: list[Callable[[], object]] = []

    def report() -> HealthReport:
        ran.append(site.clock())
        return HealthReport((low_disk(Status.FAIL),), site.clock())

    site.health = report
    context = dataclasses.replace(site.context(), start_job=later.append)
    app = log_in(
        site, TestClient(create_web_app(context), base_url=ORIGIN, client=("127.0.0.1", 1))
    )
    assert len(later) == 1 and ran == []  # the unlock started the checks in the background
    assert problems(app) == {}  # Today answers without waiting for them
    assert problems(app) == {}
    assert len(later) == 1  # and asks for no second run while they go
    later.pop()()
    assert problems(app) == {"problem:check:disk-space": "installation"}
    assert len(ran) == 1


def record(site: Site, job: str, status: JobStatus, message: str = "") -> None:
    at = site.clock()
    with site.instance.store.session() as session:
        run = session.start_job_run(job, f"job:{job}", site.instance.instance_id, None, at)
        session.finish_job_run(run, status, message, at)


def connect_cloud(site: Site) -> None:
    """Cloud storage counts as connected: its settings and sealed credentials are there."""
    instance = site.instance
    instance.set_cloud(CloudSettings("google_drive", "alex@example.com"))
    instance.cloud.credentials_file.parent.mkdir(parents=True, exist_ok=True)
    instance.cloud.credentials_file.write_bytes(b"synthetic")


@pytest.mark.spec("JOB-004.b")
def test_each_warning_opens_its_fix(site: Site, app: TestClient) -> None:
    connect_cloud(site)
    record(site, "sync", JobStatus.FAILED, "Google Drive answered 503")
    found = problems(app)
    assert found["problem:job:sync"] == "connections"


@pytest.mark.spec("HLT-013.b")
def test_no_second_card_for_a_failure_already_shown(site: Site, tmp_path: Path) -> None:
    from autodo.core import health as rules

    app = client(site, tmp_path)
    connect_cloud(site)
    record(site, "sync", JobStatus.FAILED, "Google Drive answered 503")

    def report() -> HealthReport:
        cloud = rules.cloud_storage(True, site.instance.histories(), site.clock())
        assert cloud.status is Status.FAIL
        return HealthReport((cloud,), site.clock())

    site.health = report
    assert list(problems(client(site, tmp_path))) == ["problem:job:sync"]
    assert app


def test_logins_and_changes(site: Site, app: TestClient) -> None:
    made = post(app, "/api/office/installation/logins", {
        "name": "robin", "password": "correct horse battery", "password2": "correct horse battery",
    })  # fmt: skip
    assert made.status_code == 200
    logins = app.get("/api/office/installation").json()["logins"]
    assert {(x["name"], x["you"]) for x in logins} >= {("alex", True), ("robin", False)}
    assert (
        app.delete("/api/office/installation/logins/robin", headers={"Origin": ORIGIN}).status_code
        == 200
    )
    changes = app.get("/api/office/installation/changes").json()["changes"]
    assert {"actor": "user:alex", "code": "user.removed", "facts": {"name": "robin"}} in [
        {k: c[k] for k in ("actor", "code", "facts")} for c in changes
    ]


# ── CFG-015 secrets stay out ─────────────────────────────────────────────────────
@pytest.mark.spec("CFG-015.a")
def test_secrets_never_in_an_answer(site: Site, app: TestClient) -> None:
    area = household(site)
    made = stored_service(site.instance, "cloud-model", "https://api.example.com/v1", SECRET_KEY)
    mailbox(site, "studio@example.com", area, "login failed")
    answers = [
        app.get(f"/api/{e.path.lstrip('/')}").text
        for e in ENDPOINTS
        if e.method == "GET" and "{" not in e.path and e.name != "office.may"
    ]
    answers.append(app.get(f"/api/office/connections/ai/ai:{made.id}").text)
    for secret in (SECRET_KEY, MAIL_PASSWORD):
        pieces = {secret[i : i + 6] for i in range(len(secret) - 5)}
        for answer in answers:
            assert not any(p in answer for p in pieces), (secret[:3], answer[:200])
    assert re.search(r"sk-test", " ".join(answers)) is None


# ── CFG-033 Areas ────────────────────────────────────────────────────────────────
def audit(site: Site) -> list[str]:
    with site.instance.store.session() as session:
        return [line(e) for e in session.list_events(0, 500)]


def area_named(app: TestClient, name: str) -> dict[str, Any]:
    return next(a for a in app.get("/api/office/areas").json()["areas"] if a["name"] == name)


@pytest.mark.spec("CFG-033.a", "CFG-007.a")
def test_the_list_of_areas(site: Site, app: TestClient) -> None:
    scopes = site.instance.scopes
    home = household(site)
    scopes.set_charter("alex", home, "Family of four")
    for text in ("Bin day is Tuesday", "The car is blue", "School starts at 8"):
        scopes.add_fact("alex", home, text)
    business = scopes.add_scope("alex", "Business")
    answer = app.get("/api/office/areas").json()
    assert [a["name"] for a in answer["areas"]] == ["Business", "Household"]
    assert answer["areas"][0] | {"id": 0} == {
        "id": 0,
        "name": "Business",
        "stock": "sky",
        "default": False,
        "charter": "",
        "items": 0,
        "todos": "clear",
        "earlier": [],
    }
    assert answer["areas"][0]["id"] == business.id
    house = answer["areas"][1]
    assert (house["stock"], house["charter"], house["items"], house["default"]) == (
        "mint",
        "Family of four",
        3,
        True,
    )
    assert answer["next_stock"] == "butter"
    state = app.get("/api/office").json()["areas"]
    assert state == {"names": ["Business", "Household"], "default": "Household"}


@pytest.mark.spec("CFG-033.e")
def test_which_mail_in_an_area_becomes_a_todo(site: Site, app: TestClient) -> None:
    home = household(site)
    business = site.instance.scopes.add_scope("alex", "Business").id
    assert put(app, f"/api/office/areas/{business}/todos", {"mode": "never"}).status_code == 200
    assert area_named(app, "Business")["todos"] == "never"
    assert area_named(app, "Household")["todos"] == "clear"
    options = site.instance.tuning.options(business, "mail.extract_actions")
    assert options["todos"] == "never"
    assert put(app, f"/api/office/areas/{home}/todos", {"mode": "often"}).status_code == 422
    assert put(app, "/api/office/areas/999/todos", {"mode": "never"}).status_code == 404


@pytest.mark.spec("CFG-033.b")
def test_adding_an_area_and_changing_what_it_is_about(site: Site, app: TestClient) -> None:
    household(site)
    site.instance.scopes.add_scope("alex", "Business")
    made = post(app, "/api/office/areas", {"name": "Garden", "charter": "Allotment"}).json()
    assert (made["name"], made["stock"], made["charter"]) == ("Garden", "butter", "Allotment")
    changed = put(
        app,
        f"/api/office/areas/{made['id']}",
        {"name": "Allotment garden", "charter": "Allotment, plot 12"},
    )
    assert changed.json() == {"ok": True}
    garden = area_named(app, "Allotment garden")
    assert (garden["stock"], garden["charter"]) == ("butter", "Allotment, plot 12")
    assert [(e["text"], e["by"]) for e in garden["earlier"]] == [("Allotment", "alex")]
    assert garden["earlier"][0]["at"].startswith("2026-12-09T09:00")
    said = audit(site)
    assert "area.created area=Garden" in said
    assert "area.renamed area=Allotment garden old=Garden" in said
    assert sum(s.startswith("charter.saved area=") for s in said) == 2
    taken = post(app, "/api/office/areas", {"name": "household", "charter": ""})
    assert taken.status_code == 422
    assert taken.json() == {"error": {"code": "invalid", "fields": {"name": "taken"}}}
    long = put(app, f"/api/office/areas/{made['id']}", {"name": "Garden", "charter": "x" * 8001})
    assert long.json() == {"error": {"code": "invalid", "fields": {"charter": "too_long"}}}
    assert area_named(app, "Allotment garden")["charter"] == "Allotment, plot 12"


@pytest.mark.spec("CFG-033.c")
def test_the_default_area_and_removing_one(site: Site, app: TestClient) -> None:
    scopes = site.instance.scopes
    home = household(site)
    for text in ("Bin day is Tuesday", "The car is blue", "School starts at 8"):
        scopes.add_fact("alex", home, text)
    business = scopes.add_scope("alex", "Business").id
    garden = scopes.add_scope("alex", "Garden").id
    first = app.delete(f"/api/office/areas/{home}", headers={"Origin": ORIGIN})
    assert first.json() == {"error": {"code": "default"}}
    assert put(app, f"/api/office/areas/{business}/default", {}).json() == {"ok": True}
    assert app.delete(f"/api/office/areas/{business}", headers={"Origin": ORIGIN}).json() == {
        "error": {"code": "default"}
    }
    assert app.delete(f"/api/office/areas/{home}", headers={"Origin": ORIGIN}).json() == {
        "error": {"code": "not_empty"}
    }
    assert app.delete(f"/api/office/areas/{garden}", headers={"Origin": ORIGIN}).json() == {
        "ok": True
    }
    answer = app.get("/api/office/areas").json()["areas"]
    assert [(a["name"], a["default"]) for a in answer] == [
        ("Business", True),
        ("Household", False),
    ]
    assert app.delete(f"/api/office/areas/{garden}", headers={"Origin": ORIGIN}).status_code == 404
    assert "area.removed area=Garden" in audit(site)


@pytest.mark.spec("CFG-033.d")
def test_picking_a_paper(site: Site, app: TestClient) -> None:
    household(site)
    business = site.instance.scopes.add_scope("alex", "Business").id
    assert put(app, f"/api/office/areas/{business}/paper", {"stock": "lilac"}).json() == {
        "ok": True
    }
    assert area_named(app, "Business")["stock"] == "lilac"
    shell = app.get("/api/shell").json()["areas"]
    assert {"id": business, "name": "Business", "stock": "lilac"} in shell
    pink = put(app, f"/api/office/areas/{business}/paper", {"stock": "pink"})
    assert pink.status_code == 422


# ── ID papers (CFG-040, CFG-041); numbers are made at runtime ────────────────────────────


def id_papers(app: TestClient, subject: int) -> dict[str, dict[str, object]]:
    answer = app.get(f"/api/office/know/subjects/{subject}/papers")
    assert answer.status_code == 200
    return {p["paper"]: p for p in answer.json()["papers"]}


def store_passport(site: Site, subject: int, expiry: str, made: str) -> None:
    assert site.instance.id_papers.save("alex", subject, "passport", expiry, made) is not None


@pytest.mark.spec("CFG-040.a")
def test_the_list_masked(site: Site, app: TestClient) -> None:
    noor = person(site, household(site), "Noor")
    made = number(1)
    store_passport(site, noor, "2027-04-02", made)
    rows = id_papers(app, noor)
    assert rows["passport"] == {"paper": "passport", "expiry": "2027-04-02", "last": made[-2:]}
    assert made not in str(rows)
    for other in ("id_card", "driving_licence"):
        assert (rows[other]["expiry"], rows[other]["last"]) == (None, None)


@pytest.mark.spec("CFG-040.b")
def test_show_number(site: Site, app: TestClient) -> None:
    noor = person(site, household(site), "Noor")
    made = number(2)
    store_passport(site, noor, "2027-04-02", made)
    shown = app.get(f"/api/office/know/subjects/{noor}/papers/passport/number")
    assert shown.json() == {"number": made}
    with site.instance.store.session() as session:
        events = session.list_events(0, 20)
    [read] = [e for e in events if e.code == "fact.read_sensitive"]
    assert read.actor == "user:alex" and made not in str(read.facts)


@pytest.mark.spec("CFG-040.c")
def test_a_thing_without_id_papers(site: Site, app: TestClient) -> None:
    eneco = person(site, household(site), "Eneco", "organisation")
    assert id_papers(app, eneco) == {}
    assert app.get(f"/api/office/know/subjects/{eneco}/papers/passport/number").status_code >= 400


@pytest.mark.spec("CFG-041.a")
def test_adding_a_passport(site: Site, app: TestClient) -> None:
    site.clock.now = datetime(2026, 12, 3, 9, 0, tzinfo=UTC)
    home = household(site)
    site.instance.assistant.set_level("alex", home, "todo.create", "act_with_undo")
    noor = person(site, home, "Noor")
    made = number(3)
    saved = post(
        app,
        f"/api/office/know/subjects/{noor}/papers/passport",
        {"expiry": "2027-04-02", "number": made},
    )
    assert saved.status_code == 200 and saved.json()["action"]
    row = id_papers(app, noor)["passport"]
    assert (row["expiry"], row["last"]) == ("2027-04-02", made[-2:])
    today = Today.model_validate(app.get("/api/today").json())
    assert "Renew passport: Noor" in [c.title for c in today.cards]


# ── Warranties (CFG-042, CFG-043, WRT-004) ──────────────────────────────────────────────


def warranty(app: TestClient, subject: int) -> dict[str, Any] | None:
    answer = app.get(f"/api/office/know/subjects/{subject}/warranty")
    assert answer.status_code == 200
    return answer.json()["warranty"]


@pytest.mark.spec("CFG-042.b")
def test_a_thing_without_a_warranty(site: Site, app: TestClient) -> None:
    eneco = person(site, household(site), "Eneco", "organisation")
    assert warranty(app, eneco) is None


@pytest.mark.spec("CFG-043.a", "CFG-042.a")
def test_a_longer_warranty_from_the_maker(site: Site, app: TestClient) -> None:
    thing = person(site, household(site), "Bosch dishwasher", "thing")
    first = post(app, f"/api/office/know/subjects/{thing}/warranty", {"bought_on": "2026-11-02"})
    assert first.status_code == 200
    shown = warranty(app, thing)
    assert shown is not None
    assert (shown["bought_on"], shown["until"], shown["by_law"]) == (
        "2026-11-02",
        "2028-11-02",
        True,
    )
    longer = post(
        app,
        f"/api/office/know/subjects/{thing}/warranty",
        {"bought_on": "2026-11-02", "until": "2031-11-02"},
    )
    assert longer.status_code == 200 and longer.json()["action"]
    shown = warranty(app, thing)
    assert shown is not None
    assert (shown["until"], shown["by_law"]) == ("2031-11-02", False)
    with site.instance.store.session() as session:
        (last, *_) = sorted(session.actions(tool="warranty.track"), key=lambda a: -a.id)
    assert last.actor == "user:alex"


@pytest.mark.spec("WRT-004.a")
def test_the_rows_say_the_warranty(site: Site, app: TestClient) -> None:
    site.clock.now = datetime(2026, 12, 9, 9, 0, tzinfo=UTC)
    home = household(site)
    dishwasher = person(site, home, "Bosch dishwasher", "thing")
    laptop = person(site, home, "Lenovo laptop", "thing")
    site.instance.warranties.save("alex", dishwasher, "2026-11-02")
    site.instance.warranties.save("alex", laptop, "2024-09-12")
    rows = {s["name"]: s for s in app.get("/api/office/know").json()["subjects"]}
    assert rows["Bosch dishwasher"]["warranty"] == {"until": "2028-11-02", "ended": False}
    assert rows["Lenovo laptop"]["warranty"] == {"until": "2026-09-12", "ended": True}
    assert rows["Bosch dishwasher"]["facts"] == []


@pytest.mark.spec("STO-026.a")
def test_only_services_this_install_can_sign_in_to(
    site: Site, app: TestClient, tmp_path: Path
) -> None:
    cloud = site.instance.cloud
    cloud.drivers = {
        "proton_drive": FakeProton(tmp_path / "proton").driver(),
        "google_drive": GoogleDrive(transport=FakeGoogle().http),  # no client registered
    }
    assert cloud.choices() == [("proton_drive", "Proton Drive")]
    found = app.get("/api/office/connections/storage").json()
    assert [d["id"] for d in found["drivers"]] == ["proton_drive"]
    refused = post(app, "/api/office/connections/storage", {"driver": "google_drive"})
    assert refused.status_code == 422
    assert refused.json()["error"]["fields"] == {"cloud": "not_here"}


@pytest.mark.spec("STO-026.b")
def test_a_sign_in_tool_that_cant_run_here(
    site: Site, app: TestClient, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    proton = FakeProton(tmp_path / "proton")
    site.instance.cloud.drivers = {"proton_drive": cast(CloudDriver, proton.driver())}
    for said in ("", "CPU lacks AVX support. Please consider upgrading to a newer CPU."):
        (proton.state / "no-avx").write_text(said)
        with caplog.at_level("WARNING"):
            refused = post(app, "/api/office/connections/storage", {"driver": "proton_drive"})
        assert refused.status_code == 422
        error = refused.json()["error"]
        assert (error["code"], error["fields"]) == ("refused", {"cloud": "not_here"})
    assert f"(exit {-signal.SIGILL})" in caplog.text
    assert "CPU lacks AVX support" in caplog.text
    found = app.get("/api/office/connections/storage").json()
    assert found["pending"] is None and found["services"] == [] and found["failed"] is False
    assert list((proton.root / "shm").iterdir()) == []
    assert site.instance.cloud.settings() is None
