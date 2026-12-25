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
    # The keys Google Play signs the app with again: classical, then post-quantum (Android 17+).
    "A5:6B:C3:AB:5E:5D:A3:2A:A8:7C:F7:AE:5A:16:D1:72:A7:B6:5F:F0:60:B4:8E:A3:49:ED:8E:AF:CF:BC:DC:AD",
    "74:2D:22:6D:A7:4E:92:55:B8:97:81:3C:0C:FC:83:D0:8A:A6:7E:1C:9D:78:9A:F5:C0:F1:A1:53:B3:FB:D0:B9",
)
"""SHA-256 fingerprints of the certificates the app is signed with: its upload key, and the
keys Google Play signs it with. Public values. Never a debug key's: any app could
then use the household's passkeys."""


def origin(fingerprint: str) -> str:
    """The WebAuthn origin of an app signed with the certificate of ``fingerprint``."""
    digest = bytes.fromhex(fingerprint.replace(":", ""))
    return "android:apk-key-hash:" + base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


ORIGINS = frozenset(origin(f) for f in FINGERPRINTS)
