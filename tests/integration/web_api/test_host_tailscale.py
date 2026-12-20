"""autodo opened through Tailscale on the host, not its own (web-access WEB-008).

`tailscale serve` on a NAS dials the published port on the host, so the container sees the
connection come from its gateway, with the browser's host name kept and `X-Forwarded-For` and
`Tailscale-User-Login` added. The test client arrives exactly like that. Synthetic only.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from autodo.adapters.web.app import create_web_app
from tests.fixtures.container import GATEWAY
from tests.fixtures.passkey import Authenticator
from tests.fixtures.site import Site
from tests.integration.web_api.test_passkeys import add_passkey, header, logged_in, password_login

NAS = "nas.example-tailnet.ts.net"
PAGE = f"https://{NAS}"
SERVE_HEADERS = {"X-Forwarded-For": "100.64.0.7", "Tailscale-User-Login": "alex@example.com"}


def through_serve(site: Site, origin: str = PAGE) -> TestClient:
    """A tailnet device, as `tailscale serve` on the host hands it to the container."""
    return TestClient(
        create_web_app(site.context()),
        base_url=PAGE,
        client=(GATEWAY, 50000),
        follow_redirects=False,
        headers={"Origin": origin, **SERVE_HEADERS},
    )


def lan_off(site: Site, hostnames: str) -> None:
    logged_in(site, address="https://localhost").close()
    site.instance.set_web("alex", False, hostnames)
    assert not site.instance.settings.lan and not site.instance.settings.tailnet


@pytest.mark.spec("WEB-008.a")
def test_a_phone_through_the_nas_tailscale(site: Site) -> None:
    lan_off(site, NAS)
    client = through_serve(site)
    assert client.get("/login").status_code == 200
    assert password_login(client) == 200
    answer = add_passkey(client, Authenticator(), "Phone", origin=PAGE)
    assert answer.status_code == 200, answer.text
    assert [p.host for p in header(site).passkeys_of("alex")] == [NAS]
    assert password_login(through_serve(site, origin="https://evil.example")) == 403


@pytest.mark.spec("WEB-008.b")
def test_the_name_is_not_in_host_names(site: Site) -> None:
    lan_off(site, "autodo.example.com")
    client = through_serve(site)
    assert password_login(client) == 200
    refused = client.post("/api/office/profile/passkeys/options")
    assert refused.status_code == 422 and refused.json()["error"]["code"] == "no_host_name"
