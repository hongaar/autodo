"""The Android app's identity: its id, and the certificates it is signed with (WEB-008, ADR 0022).

An app has no web address, so a phone's passkey provider signs for the app itself: the origin is
``android:apk-key-hash:`` and the hash of the app's signing certificate.
"""

from __future__ import annotations

import base64

PACKAGE = "now.autodo.app"
"""The Android app's id on Google Play (ADR 0022)."""
FINGERPRINTS: tuple[str, ...] = (
    # The upload key, which signs the app in CI (android-test-build.yml) and for Google Play.
    "DB:E9:2A:03:8B:E5:6F:9E:E0:16:A9:27:A8:9C:B5:D6:49:42:64:8B:15:04:52:1D:0F:3A:FD:3F:DC:A7:CD:56",
)
"""SHA-256 fingerprints of the certificates the app is signed with: its upload key, and Play App
Signing's key once the app is on Google Play. Public values. Never a debug key's: any app could
then use the household's passkeys."""


def origin(fingerprint: str) -> str:
    """The WebAuthn origin of an app signed with the certificate of ``fingerprint``."""
    digest = bytes.fromhex(fingerprint.replace(":", ""))
    return "android:apk-key-hash:" + base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


ORIGINS = frozenset(origin(f) for f in FINGERPRINTS)
