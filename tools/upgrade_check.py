"""The HTTP half of ``scripts/upgrade-test`` (spec REL-006). Standard library only, so it runs on
any CI runner without installing anything.

``python3 tools/upgrade_check.py seed <url> <ca.pem> <setup-token> <state.json>``
    Claims a fresh instance with a synthetic user and remembers a fact in an area. Images with the
    app's API are claimed through it; images that serve the setup pages are claimed through those.
    Writes what ``verify`` needs.
``python3 tools/upgrade_check.py verify <url> <ca.pem> <state.json>``
    Logs in to the app's API as that user and checks the area and the fact (REL-006.a).

Everything is synthetic (P2). Exit code 0 means the step passed.
"""

from __future__ import annotations

from collections.abc import Mapping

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
from typing import Any, cast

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
        self,
        method: str,
        path: str,
        form: dict[str, str] | None = None,
        body: Mapping[str, object] | None = None,
    ) -> tuple[int, str, str]:
        data = urllib.parse.urlencode(form).encode() if form is not None else None
        if body is not None:
            data = json.dumps(body).encode()
        # The URL is the script's own https://127.0.0.1:<port>, never user input.
        req = urllib.request.Request(f"{self.url}{path}", data=data, method=method)  # noqa: S310
        if body is not None:
            req.add_header("Content-Type", "application/json")
        if method != "GET":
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

    def call(self, method: str, path: str, body: Mapping[str, object] | None = None) -> object:
        code, _, text = self.request(method, f"/api{path}", body=body if method != "GET" else None)
        if code != 200:
            raise CheckFailed(f"{method} /api{path} answered {code}")
        return json.loads(text)


def areas(client: Client) -> str:
    """Where this image keeps its area pages: ``/areas``, or ``/scopes`` before ui-d11-decisions."""
    code, _, _ = client.request("GET", "/areas")
    return "/scopes" if code == 404 else "/areas"


def seed(url: str, ca: Path, token: str, state: Path) -> None:
    client = Client(url, ca)
    password = secrets.token_urlsafe(18)
    code, _, _ = client.request("GET", "/api/firstrun/setup")
    seed_with = seed_api if code == 200 else seed_pages
    seeded = seed_with(client, token, password)
    state.write_text(json.dumps(seeded), encoding="utf-8")
    print(f"upgrade-check: seeded the area {seeded['area']!r} with a fact")


def seed_api(client: Client, token: str, password: str) -> dict[str, str]:
    client.call("POST", "/firstrun/setup/token", {"token": token})
    client.call("POST", "/firstrun/setup/start", {"existing": False})
    client.call("PUT", "/firstrun/setup/machine", {"computer": INSTANCE, "language": "en"})
    user = {"user": USER, "password": password, "password2": password}
    client.call("PUT", "/firstrun/setup/user", user)
    found = cast(dict[str, Any], client.call("GET", "/firstrun/setup"))
    sheet = cast(dict[str, Any], found.get("sheet") or {})
    if not sheet.get("groups"):
        raise CheckFailed("setup showed no recovery key")
    client.call("POST", "/firstrun/setup/confirm", {"last_group": sheet["groups"][-1]})
    client.call("POST", "/firstrun/login", {"user": USER, "password": password, "next": ""})
    area = cast(dict[str, Any], client.call("GET", "/shell"))["areas"][0]
    client.call("POST", "/office/know", {"text": FACT, "area": area["id"]})
    return {"password": password, "area": area["name"]}


def seed_pages(client: Client, token: str, password: str) -> dict[str, str]:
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
    return {"password": password, "area": SCOPE}


def verify(url: str, ca: Path, state: Path) -> None:
    saved = json.loads(state.read_text(encoding="utf-8"))
    client = Client(url, ca)
    login = {"user": USER, "password": saved["password"], "next": ""}
    client.call("POST", "/firstrun/login", login)
    shell = cast(dict[str, Any], client.call("GET", "/shell"))
    found = [a["id"] for a in shell["areas"] if a["name"] == saved["area"]]
    if not found:
        raise CheckFailed(f"the area {saved['area']!r} is gone after the upgrade")
    know = cast(dict[str, Any], client.call("GET", f"/office/know?area={found[0]}"))
    if FACT not in [fact["text"] for fact in know["facts"]]:
        raise CheckFailed("the fact is gone after the upgrade")
    print("upgrade-check: the area and the fact survived")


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
