"""Instances behind a TestClient: claimed (``site``) or fresh (``fresh``), with runtime parts.

The app is a fake build (``fake_build``): an entry page, two assets and the app's own public files
(manifest and icons), as ``npm run build`` leaves them. ``Site.logged_in`` logs in through the API
as the app does.
"""

from __future__ import annotations

import shutil
import warnings
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

import pytest

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from fastapi.testclient import TestClient

from httpx2 import Response

from autodo.adapters.setup_token import SetupToken
from autodo.adapters.tls import TlsState, ensure_tls
from autodo.adapters.web.app import RuntimeWeb, WebContext, create_web_app
from autodo.core.clients import runtime_client_allowed
from autodo.core.health import HealthReport
from autodo.health import HealthService
from autodo.instance import Instance
from tests.fixtures.container import GATEWAY
from tests.fixtures.hostprobe import FakeHostProbe
from tests.fixtures.instance import PASSWORD, Clock, claim, new_instance

ORIGIN = "https://testserver"
PUBLIC = Path(__file__).parents[2] / "frontend" / "public"
"""Files the build copies to its root as they are."""
ENTRY = """<!doctype html>
<html lang="en">
<head><link rel="stylesheet" href="/assets/app.css"></head>
<body><div id="root"></div><script type="module" src="/assets/app.js"></script></body>
</html>
"""


def fake_build(folder: Path) -> Path:
    """What ``npm run build`` leaves behind, small: an entry page, two assets, the public files."""
    (folder / "assets").mkdir(parents=True, exist_ok=True)
    for public in PUBLIC.iterdir():
        shutil.copy(public, folder / public.name)
    (folder / "index.html").write_text(ENTRY, encoding="utf-8")
    (folder / "assets" / "app.js").write_text("export {};\n", encoding="utf-8")
    (folder / "assets" / "app.css").write_text("body{}\n", encoding="utf-8")
    return folder


def _inline(job: Callable[[], object]) -> None:
    job()


@dataclass
class Site:
    instance: Instance
    clock: Clock
    tls: TlsState
    setup: SetupToken
    recovery_key: str = ""
    healthy: list[bool] = field(default_factory=lambda: [True])
    runtime: str = ""
    """What the launcher reported as AUTODO_RUNTIME (CTR-005.c)."""
    host_probe: FakeHostProbe = field(default_factory=FakeHostProbe)
    """Services on "this computer" for the presets (CON-013); none answer by default."""
    health: Callable[[], HealthReport] | None = None
    built: Path | None = None
    """The app's build folder; a fake build next to the state when ``None``."""

    @property
    def state(self) -> Path:
        return self.instance.paths.root

    def context(self) -> WebContext:
        instance = self.instance

        def allowed(address: str | None) -> bool:
            lan = instance.settings.lan if instance.claimed() else False
            return runtime_client_allowed(address, lan, GATEWAY, self.runtime)

        return WebContext(
            instance,
            health=self.health,
            runtime=RuntimeWeb(
                tls=self.tls.files,
                fingerprint=self.tls.fingerprint,
                alive=lambda: self.healthy[0],
                setup=self.setup,
                client_allowed=allowed,
            ),
            start_job=_inline,
            host_probe=self.host_probe,
            built=self.built or fake_build(self.state.parent / "built"),
        )

    def client(self, address: str = "127.0.0.1") -> TestClient:
        return TestClient(
            create_web_app(self.context()),
            base_url=ORIGIN,
            client=(address, 50000),
            follow_redirects=False,
        )

    def login(self, client: TestClient, name: str = "alex", password: str = PASSWORD) -> Response:
        """Logging in as the app does (USR-004): ``POST /api/firstrun/login``."""
        return client.post(
            "/api/firstrun/login",
            json={"user": name, "password": password, "next": ""},
            headers={"Origin": ORIGIN},
        )

    def logged_in(self, name: str = "alex", address: str = "127.0.0.1") -> TestClient:
        client = self.client(address)
        response = self.login(client, name)
        assert response.status_code == 200, response.text
        return client


def make_site(
    instance: Instance, clock: Clock, recovery_key: str = "", built: Path | None = None
) -> Site:
    """A site for ``instance``; ``built`` is the app's build folder (a fake build when ``None``)."""
    tls = ensure_tls(instance.paths.tls, [], clock)
    setup = SetupToken(instance.paths.root, clock)
    return Site(instance, clock, tls, setup, recovery_key, built=built)


@pytest.fixture
def site(tmp_path: Path) -> Iterator[Site]:
    """A claimed instance with the users ``alex`` and ``sam``, locked again as after a restart."""
    claimed = claim(tmp_path / "state")
    claimed.instance.add_user("alex", "sam", PASSWORD, PASSWORD)
    claimed.instance.close()
    instance = Instance(claimed.state, claimed.clock, claimed.instance.options)
    s = make_site(instance, claimed.clock, claimed.recovery_key)
    s.health = HealthService(instance).run
    yield s
    instance.close()


@pytest.fixture
def fresh(tmp_path: Path) -> Iterator[Site]:
    """An unclaimed instance whose log printed a setup token (``site.token``)."""
    clock = Clock()
    instance = new_instance(tmp_path / "fresh-state", clock)
    s = make_site(instance, clock)
    yield s
    instance.close()
