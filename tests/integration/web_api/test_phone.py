"""The Android app's side of the instance (platform/web-access, platform/users-and-audit).

WEB-008.a/b: the app-link file, the same on every instance, without a login.
USR-012.a/b/c: Add a phone in Your profile. Synthetic only.
"""

from __future__ import annotations

from urllib.parse import parse_qs, urlsplit

import pytest

from autodo.adapters.web.phone import APP_PACKAGE
from autodo.calendar_feed import Published
from tests.fixtures.site import Site

TAILNET = "autodo.example-tailnet.ts.net"
LAN = "autodo-home.local"
LINKS = "/.well-known/assetlinks.json"


@pytest.mark.spec("WEB-008.a")
def test_app_links_without_a_login(site: Site, fresh: Site) -> None:
    for instance in (site, fresh):
        response = instance.client().get(LINKS, follow_redirects=False)
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"
        assert "default-src 'self'" in response.headers["content-security-policy"]
        assert response.headers["x-content-type-options"] == "nosniff"
        [statement] = response.json()
        assert "delegate_permission/common.get_login_creds" in statement["relation"]
        target = statement["target"]
        assert target["namespace"] == "android_app"
        assert target["package_name"] == APP_PACKAGE == "now.autodo.app"
        assert isinstance(target["sha256_cert_fingerprints"], list)


@pytest.mark.spec("WEB-008.b")
def test_app_links_the_same_everywhere(site: Site, fresh: Site) -> None:
    site.logged_in().close()
    site.instance.set_web("alex", True, LAN)
    assert site.client().get(LINKS).content == fresh.client().get(LINKS).content


def code_of(site: Site, lan: bool, names: str) -> dict[str, str | None]:
    client = site.logged_in()
    site.instance.set_web("alex", lan, names)
    return client.get("/api/office/profile/phone").json()


@pytest.mark.spec("USR-012.a")
def test_add_a_phone_on_the_tailnet(site: Site) -> None:
    client = site.logged_in()
    site.instance.set_web("alex", True, LAN)
    site.instance.calendar.set_tailscale_key("alex", "tskey-" + "auth-test-0123456789")
    site.instance.calendar.published = lambda: Published(host=TAILNET, tailnet=True)
    site.instance.setting_store.set("alex", "computer.tailnet", True)
    answer = client.get("/api/office/profile/phone").json()
    assert answer == {
        "address": f"https://{TAILNET}",
        "fingerprint": None,
        "code": f"autodo://connect?u=https://{TAILNET}",
    }
    picture = client.get("/api/office/profile/phone.svg")
    assert picture.status_code == 200
    assert picture.headers["content-type"].startswith("image/svg+xml")
    assert b"<svg" in picture.content


@pytest.mark.spec("USR-012.b")
def test_add_a_phone_on_the_lan(site: Site) -> None:
    answer = code_of(site, True, LAN)
    assert answer["address"] == f"https://{LAN}"
    fingerprint = answer["fingerprint"]
    assert fingerprint and fingerprint == site.tls.fingerprint
    query = parse_qs(urlsplit(answer["code"] or "").query)
    assert query["u"] == [f"https://{LAN}"]
    assert query["fp"] == [fingerprint.replace(":", "").lower()]
    for secret in ("password", "token", "key"):
        assert secret not in (answer["code"] or "")


@pytest.mark.spec("USR-012.c")
def test_add_a_phone_on_this_computer_only(site: Site) -> None:
    client = site.logged_in()
    site.instance.set_web("alex", False, "")
    assert client.get("/api/office/profile/phone").json() == {
        "address": None,
        "fingerprint": None,
        "code": None,
    }
    assert client.get("/api/office/profile/phone.svg").status_code == 404
