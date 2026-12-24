"""Your phones and their question for news (USR-014)."""

from __future__ import annotations

import hashlib
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.phones import key_hash
from tests.fixtures.site import Site

ORIGIN = {"Origin": "https://testserver"}
PHONE = "Pixel 8"


def add(client: TestClient, name: str = PHONE) -> dict[str, str]:
    answer = client.post("/api/office/profile/phones", json={"name": name}, headers=ORIGIN)
    assert answer.status_code == 200, answer.text
    return answer.json()


def ask(site: Site, key: str) -> Any:
    """As the app does: the key, and no session."""
    return site.client().get("/api/phones/news", headers={"Authorization": f"Bearer {key}"})


def phones(client: TestClient) -> list[dict[str, Any]]:
    return client.get("/api/office/profile").json()["phones"]


def events(site: Site) -> list[tuple[str, str]]:
    with site.instance.store.session() as session:
        return [(e.actor, e.code) for e in session.list_events(0, 50)]


def add_todo(site: Site, title: str) -> int:
    scope = site.instance.scopes.scopes()[0].id
    return site.instance.todos.add("alex", scope, title)


@pytest.mark.spec("USR-014.a")
def test_registering_a_phone(site: Site) -> None:
    client = site.logged_in()
    added = add(client, "  Pixel  8 ")
    [listed] = phones(client)
    assert (listed["id"], listed["name"], listed["last_asked"]) == (added["id"], PHONE, None)
    assert listed["added"].startswith(site.clock().date().isoformat())
    assert phones(site.logged_in("sam")) == []
    with site.instance.store.session() as session:
        [kept] = session.phones_of("alex")
    assert added["key"] not in repr(kept)
    assert kept.key_hash == hashlib.sha256(added["key"].encode()).hexdigest()
    assert ("user:alex", "phone.added") in events(site)


@pytest.mark.spec("USR-014.b")
def test_asking_for_news(site: Site) -> None:
    client = site.logged_in()
    key = add(client)["key"]
    before = ask(site, key).json()
    add_todo(site, "Pay the rent")
    add_todo(site, "Renew the parking permit")
    answer = ask(site, key)
    news = answer.json()
    assert set(news) == {"locked", "waiting", "marks"}
    assert news["locked"] is False
    assert news["waiting"] == len(news["marks"]) == before["waiting"] + 2
    assert set(before["marks"]) < set(news["marks"])
    assert "rent" not in answer.text and "todo" not in answer.text
    assert ask(site, key).json() == news
    other = add(client, "Other phone")["key"]
    assert not set(ask(site, other).json()["marks"]) & set(news["marks"])
    [mine, _] = phones(client)
    assert mine["last_asked"] is not None


@pytest.mark.spec("USR-014.c")
def test_removing_a_phone(site: Site) -> None:
    client = site.logged_in()
    added = add(client)
    path = f"/api/office/profile/phones/{added['id']}"
    assert site.logged_in("sam").delete(path, headers=ORIGIN).status_code == 404
    assert ask(site, added["key"]).status_code == 200
    assert client.delete(path, headers=ORIGIN).status_code == 200
    answer = ask(site, added["key"])
    assert answer.status_code == 401
    assert answer.json() == {"error": {"code": "unknown_phone"}}
    assert phones(client) == []
    assert ("user:alex", "phone.removed") in events(site)


@pytest.mark.spec("USR-014.d")
def test_the_key_does_nothing_else(site: Site) -> None:
    key = add(site.logged_in())["key"]
    client = site.client()
    headers = {**ORIGIN, "Authorization": f"Bearer {key}", "Cookie": f"autodo_session={key}"}
    for path in ("/api/shell", "/api/today", "/api/office/profile"):
        assert client.get(path, headers=headers).status_code == 401, path
    refused = client.post("/api/office/profile/phones", json={"name": "x"}, headers=headers)
    assert refused.status_code == 401
    assert client.get("/api/phones/news").status_code == 401


@pytest.mark.spec("USR-014.e")
def test_while_autodo_is_locked(site: Site) -> None:
    key = add(site.logged_in())["key"]
    site.instance.close()
    for sent in (key, "something-else"):
        answer = ask(site, sent)
        assert answer.status_code == 200
        assert answer.json() == {"locked": True, "waiting": 0, "marks": []}
    client = site.logged_in()
    assert ask(site, key).json()["locked"] is False
    assert phones(client)[0]["last_asked"] is not None


@pytest.mark.spec("USR-014.f")
def test_removing_a_user_removes_their_phones(site: Site) -> None:
    key = add(site.logged_in("sam"))["key"]
    assert ask(site, key).status_code == 200
    alex = site.logged_in()
    removed = alex.delete("/api/office/installation/logins/sam", headers=ORIGIN)
    assert removed.status_code == 200
    assert ask(site, key).status_code == 401
    with site.instance.store.session() as session:
        assert session.phone_by_key(key_hash(key)) is None


@pytest.mark.spec("USR-014.b")
def test_put_off_things_do_not_count(site: Site) -> None:
    key = add(site.logged_in())["key"]
    todo = add_todo(site, "Pay the rent")
    waiting = ask(site, key).json()["waiting"]
    site.instance.today.later("alex", f"todo:{todo}", "tomorrow")
    assert ask(site, key).json()["waiting"] == waiting - 1
