"""The Calendar: the port of the feed-only listener for Proton or Google Calendar (CAL-005)."""

from __future__ import annotations

from autodo.core.settings import Definition, Kind
from autodo.settings import Entry
from autodo.settings.backings import Stored

PUBLIC_PORT_SETTING = "calendar.public_port"
PUBLIC_PORT_DEFAULT = 8445
FUNNEL_PORT = 8443
"""The internet-facing port Tailscale Funnel serves the feed on (CAL-008)."""

SETTINGS = [
    Entry(
        Definition(
            PUBLIC_PORT_SETTING,
            Kind.NUMBER,
            PUBLIC_PORT_DEFAULT,
            "Calendar",
            "Port of the public calendar feed",
            "Where the feed for Proton or Google Calendar listens, inside the container.",
            low=1024,
            high=65535,
        ),
        Stored(),
    ),
]
