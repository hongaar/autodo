"""A stand-in for ``https://autodo.now/releases.json`` (platform/releases, REL-018, REL-019).

Every version is synthetic. The transport records every request that reaches it, so a test can
prove what was sent, and that nothing was.
"""

from __future__ import annotations

import json

from autodo.adapters.net.release_feed import AutodoNowFeed
from tests.fixtures.fx import Network

__all__ = ["Network", "feed", "releases_json"]


def releases_json(stable: str | None = "1.1.0", nxt: str | None = None) -> bytes:
    """A ``releases.json`` as the site build writes it (WWW-005), with synthetic digests."""

    def channel(version: str | None) -> dict[str, str] | None:
        if version is None:
            return None
        return {
            "version": version,
            "image": "ghcr.io/hongaar/autodo",
            "digest": "sha256:" + "0" * 64,
            "changelog": f"https://autodo.now/changelog/#v{version}",
            "launcher_sha256": "1" * 64,
            "published": "2026-12-01",
        }

    channels = {"stable": channel(stable), "next": channel(nxt or stable)}
    return (json.dumps({"channels": channels}, indent=2, sort_keys=True) + "\n").encode()


def feed(network: Network) -> AutodoNowFeed:
    return AutodoNowFeed(network)
