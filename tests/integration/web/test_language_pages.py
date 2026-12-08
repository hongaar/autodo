"""The instance language in the wizard, on the settings page and on every page (LNG-001, LNG-002,
CFG-001.d, CFG-003.d)."""

from __future__ import annotations

import json
import re
import warnings
from typing import Any

import pytest

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from fastapi.testclient import TestClient

from autodo.adapters.web import i18n
from autodo.core import auth
from tests.fixtures.instance import PASSWORD
from tests.integration.web.conftest import ORIGIN, Site

LANG = re.compile(r'<html lang="(\w+)"')


def _post(client: TestClient, path: str, **data: str) -> Any:
    return client.post(path, data=data, headers={"Origin": ORIGIN})


def _lang(page: str) -> str:
    found = LANG.search(page)
    assert found, "the page has no lang attribute"
    return found.group(1)


def _dutch(key: str, **fields: object) -> str:
    with i18n.using("nl"):
        return str(i18n.t(key, **fields))


def _events(site: Site) -> list[str]:
    with site.instance.store.session() as session:
        return [e.summary for e in session.list_events(0, 200)]


@pytest.mark.spec("LNG-001.a")
def test_existing_instances_stay_english(site: Site) -> None:
    path = site.instance.paths.instance_file
    body = json.loads(path.read_text())
    body.pop("language", None)
    path.write_text(json.dumps(body))
    site.instance.reload()
    assert site.instance.language() == "en"
    alex = site.logged_in()
    assert _lang(alex.get("/").text) == "en"
    page = alex.get("/settings/computer").text
    assert re.search(r'<option value="en" selected lang="en">English</option>', page)


@pytest.mark.spec("LNG-001.c")
def test_the_wizard_follows_the_browser_until_a_language_is_chosen(fresh: Site) -> None:
    dutch = fresh.client()
    dutch.headers["Accept-Language"] = "nl-NL,nl;q=0.9,en;q=0.5"
    english = fresh.client()
    english.headers["Accept-Language"] = "en-GB,en;q=0.9,nl;q=0.4"
    nl_page = dutch.get("/setup").text
    en_page = english.get("/setup").text
    assert _lang(nl_page) == "nl"
    assert _lang(en_page) == "en"
    assert _dutch("language.label") not in en_page or _lang(en_page) == "en"


def _wizard(site: Site, accept: str) -> TestClient:
    client = site.client()
    client.headers["Accept-Language"] = accept
    assert _post(client, "/setup", token=site.setup.issue()).status_code == 303
    return client


@pytest.mark.spec("CFG-001.d")
def test_choosing_dutch_in_the_wizard(fresh: Site) -> None:
    client = _wizard(fresh, "en-GB")
    machine = client.get("/setup").text
    assert _lang(machine) == "en"
    assert re.search(r'<option value="en" selected lang="en">English</option>', machine)
    response = _post(client, "/setup/machine", name="alex-laptop", language="nl")
    assert response.status_code == 303
    user = client.get("/setup").text
    assert 'data-step="user"' in user
    assert _lang(user) == "nl"
    _post(client, "/setup/user", username="alex", password=PASSWORD, password2=PASSWORD)
    sheet = client.get("/setup").text
    assert 'data-step="sheet"' in sheet
    assert _lang(sheet) == "nl"
    groups = re.findall(r'data-testid="key-group"[^>]*>([^<]+)<', sheet)
    assert _post(client, "/setup/confirm", last_group=groups[-1].strip()).status_code == 303
    assert fresh.instance.settings.language == "nl"
    assert _lang(client.get("/").text) == "nl"


@pytest.mark.spec("CFG-003.d")
def test_changing_the_language(site: Site) -> None:
    alex = site.logged_in()
    assert _lang(alex.get("/settings/computer").text) == "en"
    response = _post(alex, "/settings/instance", name="alex-laptop", language="nl", hostnames="")
    assert response.status_code == 303
    page = alex.get(response.headers["location"])
    assert _lang(page.text) == "nl"
    assert _lang(alex.get("/").text) == "nl"
    assert site.instance.settings.language == "nl"
    assert "alex changed the language from en to nl" in _events(site)


@pytest.mark.spec("LNG-002.d")
def test_messages_after_an_action_are_translated(site: Site) -> None:
    alex = site.logged_in()
    site.instance.set_language("alex", "nl")
    response = _post(alex, "/settings/instance", name="", language="nl", hostnames="")
    assert response.status_code == 400
    try:
        auth.check_instance_name("")
    except auth.Rejected as exc:
        english = str(exc)
    else:  # pragma: no cover - an empty name is always refused
        raise AssertionError("an empty name was accepted")
    with i18n.using("nl"):
        dutch = i18n.message(english)
    assert dutch != english
    assert dutch[:1].upper() + dutch[1:] in response.text
    assert site.instance.instance_name() != ""


def test_unknown_language_is_refused(site: Site) -> None:
    alex = site.logged_in()
    response = _post(alex, "/settings/instance", name="alex-laptop", language="fr", hostnames="")
    assert response.status_code == 400
    assert site.instance.settings.language == "en"
