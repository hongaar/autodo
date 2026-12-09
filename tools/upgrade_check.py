"""The HTTP half of ``scripts/upgrade-test`` (spec REL-006). Standard library only, so it runs on
any CI runner without installing anything.

``python3 tools/upgrade_check.py seed <url> <ca.pem> <setup-token> <state.json>``
    Claims a fresh instance through the setup wizard with a synthetic user and adds a scope and a
    fact. Writes what ``verify`` needs. It works with wizards before and after the setup-or-restore
    choice was removed (change storage-drivers-sync).
``python3 tools/upgrade_check.py verify <url> <ca.pem> <state.json>``
    Logs in as that user and checks the scope and the fact (REL-006.a).

Everything is synthetic (P2). Exit code 0 means the step passed.
"""

from __future__ import annotations

import http.cookiejar
import json
import re
import secrets
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

USER = "upgrade-test"
INSTANCE = "upgrade-test"
SCOPE = "Example Household"
FACT = "The example boiler was serviced in March"


class CheckFailed(Exception):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_args: object, **_kwargs: object) -> None:
        return None


class Client:
    def __init__(self, url: str, ca: Path) -> None:
        self.url = url.rstrip("/")
        context = ssl.create_default_context(cafile=str(ca))
        context.check_hostname = False  # the instance certificate names localhost, not 127.0.0.1
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=context),
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
            _NoRedirect(),
        )

    def request(
        self, method: str, path: str, form: dict[str, str] | None = None
    ) -> tuple[int, str, str]:
        data = urllib.parse.urlencode(form).encode() if form is not None else None
        # The URL is the script's own https://127.0.0.1:<port>, never user input.
        req = urllib.request.Request(f"{self.url}{path}", data=data, method=method)  # noqa: S310
        if method == "POST":
            req.add_header("Origin", self.url)
        try:
            with self.opener.open(req, timeout=30) as response:
                return (
                    response.status,
                    response.headers.get("Location", ""),
                    response.read().decode(),
                )
        except urllib.error.HTTPError as exc:
            return exc.code, exc.headers.get("Location", ""), exc.read().decode()

    def get(self, path: str) -> str:
        code, _, body = self.request("GET", path)
        if code != 200:
            raise CheckFailed(f"GET {path} answered {code}")
        return body

    def post(self, path: str, **form: str) -> tuple[int, str, str]:
        code, location, body = self.request("POST", path, form)
        if code >= 400:
            raise CheckFailed(f"POST {path} answered {code}")
        return code, location, body


def areas(client: Client) -> str:
    """Where this image keeps its area pages: ``/areas``, or ``/scopes`` before ui-d11-decisions."""
    code, _, _ = client.request("GET", "/areas")
    return "/scopes" if code == 404 else "/areas"


def seed(url: str, ca: Path, token: str, state: Path) -> None:
    client = Client(url, ca)
    password = secrets.token_urlsafe(18)
    client.post("/setup", token=token)
    if 'action="/setup/choose"' in client.get("/setup"):  # images before storage-drivers-sync
        client.post("/setup/choose", mode="new")
    client.post("/setup/machine", name=INSTANCE)
    client.post("/setup/user", username=USER, password=password, password2=password)
    groups = re.findall(r'data-testid="key-group">([^<]+)<', client.get("/setup"))
    if not groups:
        raise CheckFailed("the setup wizard showed no recovery key")
    client.post("/setup/confirm", last_group=groups[-1])
    base = areas(client)
    _, location, _ = client.post(base, name=SCOPE)
    match = re.match(rf"{base}/(\d+)", location)
    if not match:
        raise CheckFailed(f"adding a scope redirected to {location!r}")
    scope_id = match.group(1)
    client.post(f"{base}/{scope_id}/memory/facts", text=FACT)
    if FACT not in client.get(f"{base}/{scope_id}/memory"):
        raise CheckFailed("the fact isn't on the memory page")
    state.write_text(json.dumps({"password": password, "scope_id": scope_id}), encoding="utf-8")
    print("upgrade-check: seeded a scope and a fact")


def verify(url: str, ca: Path, state: Path) -> None:
    saved = json.loads(state.read_text(encoding="utf-8"))
    client = Client(url, ca)
    code, location, _ = client.request(
        "POST", "/login", {"username": USER, "password": saved["password"]}
    )
    if code != 303 or location.startswith("/login"):
        raise CheckFailed(f"login after the upgrade answered {code} {location}")
    base = areas(client)
    if SCOPE not in client.get(base):
        raise CheckFailed("the scope is gone after the upgrade")
    if FACT not in client.get(f"{base}/{saved['scope_id']}/memory"):
        raise CheckFailed("the fact is gone after the upgrade")
    print("upgrade-check: the scope and the fact survived")


def main(argv: list[str]) -> int:
    try:
        if len(argv) == 5 and argv[0] == "seed":
            seed(argv[1], Path(argv[2]), argv[3], Path(argv[4]))
            return 0
        if len(argv) == 4 and argv[0] == "verify":
            verify(argv[1], Path(argv[2]), Path(argv[3]))
            return 0
    except (CheckFailed, OSError) as exc:
        print(f"upgrade-check: FAIL: {exc}", file=sys.stderr)
        return 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
