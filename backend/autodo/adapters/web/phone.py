"""The Android app's side of the instance: the app-link file (WEB-008) and Add a phone (USR-012).

The code is ``autodo://connect?u=<address>``, with ``&fp=<sha256>`` when the address carries the
instance CA's certificate. It holds no secret: only an address that is already private to the
household's network.
"""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from typing import Any
from urllib.parse import quote, urlsplit

import segno

APP_PACKAGE = "now.autodo.app"
"""The Android app's id on Google Play (ADR 0022)."""
APP_FINGERPRINTS: tuple[str, ...] = (
    # The upload key, which signs the app in CI (android-test-build.yml) and for Google Play.
    "DB:E9:2A:03:8B:E5:6F:9E:E0:16:A9:27:A8:9C:B5:D6:49:42:64:8B:15:04:52:1D:0F:3A:FD:3F:DC:A7:CD:56",
)
"""SHA-256 fingerprints of the certificates the app is signed with: its upload key, and Play App
Signing's key once the app is on Google Play. Public values. Never a debug key's: any app could
then use the household's passkeys."""


def asset_links() -> list[dict[str, Any]]:
    """The same statement on every instance: the app may use this site's passkeys (WEB-008)."""
    return [
        {
            "relation": [
                "delegate_permission/common.get_login_creds",
                "delegate_permission/common.handle_all_urls",
            ],
            "target": {
                "namespace": "android_app",
                "package_name": APP_PACKAGE,
                "sha256_cert_fingerprints": list(APP_FINGERPRINTS),
            },
        }
    ]


@dataclass(frozen=True)
class PhoneCode:
    address: str | None
    """The address a phone can reach, or ``None`` when autodo is open on this computer only."""
    fingerprint: str | None
    """The instance CA certificate's SHA-256, when the address carries its certificate."""

    @property
    def text(self) -> str | None:
        if self.address is None:
            return None
        code = f"autodo://connect?u={quote(self.address, safe=':/')}"
        if self.fingerprint:
            code += f"&fp={self.fingerprint.replace(':', '').lower()}"
        return code

    def svg(self) -> bytes:
        text = self.text
        if text is None:
            raise ValueError("no address")
        out = BytesIO()
        segno.make(text, error="m").save(
            out, kind="svg", scale=8, border=2, dark="#121750", light="#ffffff"
        )
        return out.getvalue()


def phone_code(
    tailnet_url: str | None, lan: bool, hostnames: list[str], ca_fingerprint: str | None
) -> PhoneCode:
    """The tailnet name while open on the tailnet, else the first LAN name while LAN access is on
    (USR-012)."""
    if tailnet_url:
        return PhoneCode(tailnet_url.rstrip("/"), None)
    if lan and hostnames:
        host = hostnames[0]
        # The tailnet's own name never carries the instance CA's certificate (ADR 0019).
        own = not (urlsplit(f"https://{host}").hostname or "").endswith(".ts.net")
        return PhoneCode(f"https://{host}", ca_fingerprint if own else None)
    return PhoneCode(None, None)
