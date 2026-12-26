"""When each job is due (spec CTR-006, design 5). Pure rules; the thread lives in an adapter."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta

from autodo.ports.jobs import JOBS

INTERVALS: dict[str, timedelta] = {
    "memory-update": timedelta(hours=24),
    "deadlines": timedelta(hours=24),
}
SYNC_JOB = "sync"
"""Makes the backup; its interval is a setting (STO-027), and it is due only while cloud storage is
connected (CTR-006, STO-008)."""
BACKUP_SETTING = "backup.every_minutes"
BACKUP_DEFAULT = 60
BACKUP_MIN = 15
BACKUP_MAX = 1440
DEADLINES_JOB = "deadlines"
"""Gives deadlines that came up their todo, and settles replaced ones (TSK-003, TSK-005)."""
SWEEP_JOB = "mail-sweep"
"""Its interval is a setting (MIN-002.b), and it is due only while there is a mailbox."""
BANK_JOB = "bank-fetch"
BANK_INTERVAL = timedelta(hours=12)
"""Fetches the bank connections' accounts; due only at night with an account to fetch, so the
interval keeps it to once a night (SEB-003)."""
FX_JOB = "fx-rates-fetch"
FX_INTERVAL = timedelta(hours=24)
"""Fetches exchange rates; due only while the exchange rates connection is on (FX-001, FX-003)."""
RELEASE_JOB = "release-check"
RELEASE_INTERVAL = timedelta(hours=24)
"""Asks autodo.now for the newest release; at every start, then daily, while on (REL-019)."""
INBOX_JOB = "inbox-sweep"
INBOX_INTERVAL = timedelta(minutes=15)
"""Reads the inbox folder; due while there is one to read or a file to retry (INB-003, CTR-006)."""
SEARCH_REINDEX_JOB = "search-reindex"
"""Builds the search index again; run from the jobs page (SRH-002.b)."""
SEARCH_EMBED_JOB = "search-embed"
SEARCH_EMBED_INTERVAL = timedelta(minutes=5)
"""Embeds changed items; due while there is an embedding model (SRH-009)."""
PAPER_COPY_JOB = "paper-copy"
PAPER_COPY_INTERVAL = timedelta(minutes=1)
"""Keeps the readable copy of the papers on this computer; due while that copy is on (ARC-014)."""
PAPER_COPY_SERVICE_INTERVAL = timedelta(minutes=15)
"""The same for a copy in cloud storage (ARC-014.d)."""
CATCH_UP_DELAY = timedelta(seconds=60)
"""How long after start-up the scheduler first looks, so the server comes up first."""


def due_jobs(
    latest_starts: Mapping[str, datetime | None],
    now: datetime,
    intervals: Mapping[str, timedelta] = INTERVALS,
) -> list[str]:
    """Jobs whose interval has passed since their latest run started, or that never ran.

    Intervals count from the latest start whatever its outcome, so a failing job retries at its
    normal pace. A job overdue by several intervals is due once, not once per missed interval.
    """
    due: list[str] = []
    for job in JOBS:
        interval = intervals.get(job)
        if interval is None:
            continue
        latest = latest_starts.get(job)
        if latest is None or now - latest >= interval:
            due.append(job)
    return due
