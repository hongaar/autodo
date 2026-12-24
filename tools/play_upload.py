"""Upload the Android app's bundle to Google Play's internal testing track (spec REL-023).

``python -m tools.play_upload <bundle.aab> <version>``, with a Google access token in
``PLAY_ACCESS_TOKEN``; run by ``android-play.yml``. It knows no other track, so nothing here can
publish to production. Google Play refuses a finished release for an app that was never published;
then the release is left as a draft, and rolling it out is a click in Play Console.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

PACKAGE = "now.autodo.app"
TRACK = "internal"
HOST = "https://androidpublisher.googleapis.com"
API = f"{HOST}/androidpublisher/v3/applications/{PACKAGE}/edits"
UPLOAD = f"{HOST}/upload/androidpublisher/v3/applications/{PACKAGE}/edits"
DRAFT_APP = "draft app"

type Send = Callable[[str, str, bytes, str], dict[str, Any]]
"""Method, address, body and content type of a request; the JSON answer."""


class PlayError(Exception):
    pass


def _sender(token: str) -> Send:
    def send(method: str, url: str, body: bytes, content_type: str) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {token}", "Content-Type": content_type}
        request = urllib.request.Request(url, data=body, method=method, headers=headers)  # noqa: S310
        try:
            with urllib.request.urlopen(request, timeout=300) as answer:  # noqa: S310
                return cast(dict[str, Any], json.loads(answer.read() or b"{}"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")
            raise PlayError(f"Google Play answered {exc.code}: {detail}") from exc

    return send


def _release(send: Send, bundle: bytes, version: str, status: str) -> None:
    def call(method: str, url: str, body: object = None) -> dict[str, Any]:
        return send(method, url, json.dumps(body or {}).encode(), "application/json")

    edit = call("POST", API)["id"]
    uploaded = send(
        "POST", f"{UPLOAD}/{edit}/bundles?uploadType=media", bundle, "application/octet-stream"
    )
    release = {"name": version, "versionCodes": [str(uploaded["versionCode"])], "status": status}
    call("PUT", f"{API}/{edit}/tracks/{TRACK}", {"track": TRACK, "releases": [release]})
    call("POST", f"{API}/{edit}:commit")


def upload(send: Send, bundle: bytes, version: str) -> str:
    """The release's status on the internal track: ``completed``, or ``draft`` for a draft app.

    An edit that is not committed changes nothing, so the second try starts a new one."""
    try:
        _release(send, bundle, version, "completed")
    except PlayError as exc:
        if DRAFT_APP not in str(exc):
            raise
        _release(send, bundle, version, "draft")
        return "draft"
    return "completed"


def main(argv: list[str]) -> int:
    token = os.environ.get("PLAY_ACCESS_TOKEN", "")
    if len(argv) != 2 or not token:
        print("usage: PLAY_ACCESS_TOKEN=… python -m tools.play_upload <bundle.aab> <version>")
        return 2
    bundle, version = argv
    try:
        status = upload(_sender(token), Path(bundle).read_bytes(), version)
    except (PlayError, OSError) as exc:
        print(f"::error::{exc}")
        return 1
    if status == "draft":
        print(f"::warning::{version} is a draft: roll it out in Play Console, Internal testing")
    else:
        print(f"::notice::{version} is on Google Play's internal testing track")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
