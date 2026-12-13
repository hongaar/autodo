"""The app's address and the API's conventions (API-002, API-003, API-005 to API-007,
UIX-023.a). Synthetic only."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi import APIRouter, Request

from autodo.adapters.web.api import _deps
from tests.fixtures.areas import area
from tests.fixtures.instance import PASSWORD
from tests.fixtures.sharing import Pair, pair
from tests.fixtures.site import ORIGIN, Site, make_site
from tests.integration.web_api.conftest import app_client, fake_build, log_in


def areas(site: Site) -> dict[str, int]:
    for name in ("Household", "Business"):
        area(site.instance, name)
    return {s.name: s.id for s in site.instance.scopes.areas()}


def put(client: Any, path: str, body: object, origin: str = ORIGIN) -> Any:
    return client.put(path, json=body, headers={"Origin": origin})


# ── API-007 the app at the root ──────────────────────────────────────────────────
@pytest.mark.spec("API-007.a")
def test_deep_links_open_the_app(app: Any) -> None:
    page = app.get("/papers")
    assert page.status_code == 200
    assert '<div id="root"></div>' in page.text
    policy = page.headers["content-security-policy"]
    assert "default-src 'self'" in policy and "script-src 'self'" in policy
    assert page.headers["cache-control"] == "no-store"
    for asset in ("/assets/app.js", "/assets/app.css"):
        found = app.get(asset)
        assert found.status_code == 200, asset
        assert "immutable" in found.headers["cache-control"]
    assert app.get("/assets/missing.js").status_code == 404


@pytest.mark.spec("API-007.b")
def test_back_where_you_were_after_logging_in(site: Site, built: Path) -> None:
    client = app_client(site, built)
    first = client.get("/mail")
    assert first.status_code == 303
    assert first.headers["location"] == "/login?next=/mail"
    assert client.get("/login?next=/mail").status_code == 200
    done = client.post(
        "/api/firstrun/login",
        json={"user": "alex", "password": PASSWORD, "next": "/mail"},
        headers={"Origin": ORIGIN},
    )
    assert done.status_code == 200 and done.json() == {"to": "/mail"}
    elsewhere = client.post(
        "/api/firstrun/login",
        json={"user": "alex", "password": PASSWORD, "next": "https://elsewhere.example/"},
        headers={"Origin": ORIGIN},
    )
    assert elsewhere.json() == {"to": "/"}


def test_not_built(site: Site, tmp_path: Path) -> None:
    client = log_in(site, app_client(site, tmp_path / "missing"))
    assert client.get("/").status_code == 503


@pytest.mark.spec("UIX-023.a")
def test_the_theme_is_on_the_entry_page(site: Site, built: Path) -> None:
    client = log_in(site, app_client(site, built))
    site.instance.set_theme("alex", "dark")
    page = client.get("/", headers={"Sec-CH-Prefers-Color-Scheme": "light"})
    assert '<html lang="en" data-theme="dark">' in page.text
    other = log_in(site, app_client(site, built), "sam")
    assert '<html lang="en">' in other.get("/").text


@pytest.mark.spec("UIX-030.b")
def test_the_look_is_on_the_entry_page(site: Site, built: Path) -> None:
    alex = log_in(site, app_client(site, built))
    assert put(alex, "/api/settings/look.text_size", {"value": "large"}).is_success
    assert put(alex, "/api/settings/look.motion", {"value": False}).is_success
    assert '<html lang="en" data-text="large" data-motion="off">' in alex.get("/").text
    sam = log_in(site, app_client(site, built), "sam")
    assert '<html lang="en">' in sam.get("/").text


@pytest.mark.spec("UIX-006.a")
def test_each_user_chooses_their_theme(site: Site, built: Path) -> None:
    first = log_in(site, app_client(site, built))
    assert put(first, "/api/settings/look.night_shift", {"value": "always"}).is_success
    sam = log_in(site, app_client(site, built), "sam")
    assert put(sam, "/api/settings/look.night_shift", {"value": "never"}).is_success
    second = log_in(site, app_client(site, built))
    page = second.get("/", headers={"Sec-CH-Prefers-Color-Scheme": "light"}).text
    assert '<html lang="en" data-theme="dark">' in page
    assert page.index('data-theme="dark"') < page.index("<script")
    assert '<html lang="en" data-theme="light">' in sam.get("/").text


@pytest.mark.spec("LNG-001.a")
def test_existing_instances_stay_english(site: Site, built: Path) -> None:
    client = log_in(site, app_client(site, built))
    assert site.instance.settings.language == "en"
    assert client.get("/").text.startswith('<!doctype html>\n<html lang="en"')
    found = client.get("/api/settings").json()
    (language,) = [s for s in found["settings"] if s["key"] == "you.language"]
    assert language["value"] == "en"


@pytest.mark.spec("LNG-001.c")
def test_setting_up_follows_the_browser(fresh: Site, built: Path) -> None:
    client = app_client(fresh, built)
    dutch = client.get("/setup", headers={"Accept-Language": "nl-NL,nl;q=0.9,en;q=0.5"})
    english = client.get("/setup", headers={"Accept-Language": "en-GB,en;q=0.9"})
    assert '<html lang="nl">' in dutch.text
    assert '<html lang="en">' in english.text


# ── API-002 session and cross-site check ─────────────────────────────────────────
@pytest.mark.spec("API-002.a")
def test_no_session(site: Site, built: Path) -> None:
    client = app_client(site, built)
    for cookies in ({}, {"__Host-autodo_session": "expired"}):
        client.cookies.clear()
        for name, value in cookies.items():
            client.cookies.set(name, value)
        answer = client.get("/api/shell")
        assert answer.status_code == 401
        assert answer.json() == {"error": {"code": "login_required"}}
        assert "location" not in answer.headers


@pytest.mark.spec("API-002.b")
def test_foreign_origin(site: Site, app: Any) -> None:
    ids = areas(site)
    answer = put(
        app, "/api/shell/area", {"area": ids["Business"]}, origin="https://elsewhere.example"
    )
    assert answer.status_code == 403
    assert site.instance.chosen_area("alex") is None


@pytest.mark.spec("API-002.c")
def test_read_only_computer(tmp_path: Path) -> None:
    p: Pair = pair(tmp_path)
    try:
        reader = make_site(p.sam, p.clock)
        client = log_in(reader, app_client(reader, fake_build(tmp_path / "built")), "sam")
        area = p.sam.scopes.areas()[0].id
        answer = put(client, "/api/shell/area", {"area": area})
        assert answer.status_code == 423
        assert answer.json() == {"error": {"code": "read_only"}}
        assert p.sam.chosen_area("sam") is None
    finally:
        p.close()


# ── API-003 errors as codes ──────────────────────────────────────────────────────
@pytest.mark.spec("API-003.a")
def test_unknown_endpoint(app: Any) -> None:
    answer = app.get("/api/nothing-here")
    assert answer.status_code == 404
    assert answer.json() == {"error": {"code": "not_found"}}


@pytest.mark.spec("API-003.b")
def test_refused_body(site: Site, app: Any) -> None:
    areas(site)
    answer = put(app, "/api/shell/area", {"area": 999})
    assert answer.status_code == 422
    assert answer.json() == {"error": {"code": "invalid", "fields": {"area": "unknown"}}}
    wrong = put(app, "/api/shell/area", {"area": "Business"})
    assert wrong.json() == {"error": {"code": "invalid", "fields": {"area": "wrong_type"}}}


# ── API-005 the area of a list ───────────────────────────────────────────────────
listing = APIRouter()
ROWS = (("synthetic household letter", "Household"), ("synthetic invoice", "Business"))


@listing.get("/test-list")
def _test_list(request: Request, areas: _deps.AreaFilter) -> Any:  # pyright: ignore[reportUnusedFunction]
    by_name = {s.name: s.id for s in _deps.instance(request).scopes.scopes()}
    rows = [(title, by_name[scope]) for title, scope in ROWS]
    return [
        {"title": title, "area": areas.area_of(scope)}
        for title, scope in rows
        if areas.keeps(scope)
    ]


@pytest.fixture
def with_list(app: Any) -> Any:
    api = next(r for r in app.app.routes if getattr(r, "path", "") == "/api").app  # pyright: ignore[reportAttributeAccessIssue]
    api.include_router(listing)
    return app


@pytest.mark.spec("API-005.a")
def test_narrowed_to_business(site: Site, with_list: Any) -> None:
    ids = areas(site)
    site.instance.scopes.add_scope("alex", "Clients")
    both = with_list.get("/api/test-list").json()
    assert {r["area"] for r in both} == {ids["Household"], ids["Business"]}
    only = with_list.get(f"/api/test-list?area={ids['Business']}").json()
    assert only == [{"title": "synthetic invoice", "area": ids["Business"]}]


@pytest.mark.spec("API-005.b")
def test_unknown_area(site: Site, with_list: Any) -> None:
    areas(site)
    answer = with_list.get("/api/test-list?area=999")
    assert answer.status_code == 422
    assert answer.json() == {"error": {"code": "invalid", "fields": {"area": "unknown"}}}


# ── API-006 the shell ────────────────────────────────────────────────────────────
@pytest.mark.spec("API-006.a")
def test_the_shell_knows_alex(site: Site, built: Path, app: Any) -> None:
    ids = areas(site)
    first = app.get("/api/shell").json()
    assert first == {
        "user": "alex",
        "name": "alex",
        "language": "en",
        "theme": None,
        "areas": [
            {"id": ids["Business"], "name": "Business", "stock": "sky"},
            {"id": ids["Household"], "name": "Household", "stock": "mint"},
        ],
        "area": None,
    }
    assert put(app, "/api/shell/area", {"area": ids["Business"]}).json() == {"ok": True}
    second = log_in(site, app_client(site, built))
    assert second.get("/api/shell").json()["area"] == ids["Business"]
    assert put(app, "/api/shell/area", {"area": None}).status_code == 200
    assert second.get("/api/shell").json()["area"] is None


def test_an_areas_paper_can_change(site: Site, app: Any) -> None:
    ids = areas(site)
    assert put(app, f"/api/shell/areas/{ids['Business']}", {"stock": "butter"}).status_code == 200
    assert app.get("/api/shell").json()["areas"][0]["stock"] == "butter"
    refused = put(app, f"/api/shell/areas/{ids['Business']}", {"stock": "pink"})
    assert refused.json() == {"error": {"code": "invalid", "fields": {"stock": "unknown"}}}
