"""Mail: how often autodo looks for new mail (MIN-002)."""

from __future__ import annotations

from autodo.core.mail.rules import SWEEP_DEFAULT, SWEEP_MAX, SWEEP_MIN, SWEEP_SETTING
from autodo.core.settings import Definition, Kind
from autodo.settings import Entry
from autodo.settings.backings import Stored

SETTINGS = [
    Entry(
        Definition(
            "mail.check_minutes",
            Kind.NUMBER,
            SWEEP_DEFAULT,
            "Mail",
            "How often I look for new mail",
            "Shorter is quicker, and costs a little more.",
            low=SWEEP_MIN,
            high=SWEEP_MAX,
            unit="minutes",
        ),
        Stored(SWEEP_SETTING),
    ),
]
