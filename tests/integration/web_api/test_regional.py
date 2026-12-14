"""Regional settings and the AI cost in Connections, through the API (CFG-037, CFG-038, LNG-012)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.fixtures.site import ORIGIN, Site
from tests.integration.web_api.conftest import app_client, log_in
from tests.integration.web_api.test_office import attempt

H = {"Origin": ORIGIN}


def setting_events(site: Site, key: str) -> list[Any]:
    with site.instance.store.session() as session:
        return [e for e in session.list_events(0, 500) if e.kind == "setting" and key in str(e)]


@pytest.mark.spec("CFG-037.a")
def test_the_language_is_for_everyone(site: Site, built: Path) -> None:
    alex = log_in(site, app_client(site, built))
    assert (
        alex.put("/api/settings/region.language", json={"value": "nl"}, headers=H).status_code
        == 200
    )
    assert site.instance.language() == "nl"
    sam_shell = log_in(site, app_client(site, built), "sam").get("/api/shell").json()
    assert sam_shell["language"] == "nl"


@pytest.mark.spec("CFG-037.b", "LNG-012.a", "LNG-012.b")
def test_the_time_format_is_for_everyone(site: Site, built: Path) -> None:
    alex = log_in(site, app_client(site, built))
    assert alex.get("/api/shell").json()["time_format"] == "24h"
    assert (
        alex.put("/api/settings/region.time_format", json={"value": "12h"}, headers=H).status_code
        == 200
    )
    assert (
        log_in(site, app_client(site, built), "sam").get("/api/shell").json()["time_format"]
        == "12h"
    )
    assert (
        alex.put("/api/settings/region.time_format", json={"value": "6h"}, headers=H).status_code
        == 422
    )


@pytest.mark.spec("CFG-038.a")
def test_changing_what_ai_may_cost(site: Site, app: Any) -> None:
    llm = site.instance.llm
    site.instance.setting_store.set("alex", "ai.monthly_limit", "10.00")
    with site.instance.store.session() as session:
        session.add_attempts([attempt(site, "mail.triage", 3_120_000)])
    ai = app.get("/api/office/connections").json()["ai"]
    assert ai["spent"] == {"minor": 312, "currency": llm.currency()}
    assert ai["limit"] == {"minor": 1000, "currency": llm.currency()}
    assert (
        app.put("/api/settings/ai.monthly_limit", json={"value": "15"}, headers=H).status_code
        == 200
    )
    assert app.get("/api/office/connections").json()["ai"]["limit"]["minor"] == 1500
    assert setting_events(site, "ai.monthly_limit")
    assert (
        app.put("/api/settings/ai.monthly_limit", json={"value": None}, headers=H).status_code
        == 200
    )
    assert app.get("/api/office/connections").json()["ai"]["limit"] is None
