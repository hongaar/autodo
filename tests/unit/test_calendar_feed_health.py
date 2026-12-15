"""The ``calendar-feed`` health check's rule (CAL-011)."""

from __future__ import annotations

import pytest

from autodo.core.health import Status, calendar_feed


@pytest.mark.spec("CAL-011.a")
@pytest.mark.parametrize(
    ("public", "host", "problem", "status", "code"),
    [
        (False, None, "offline", Status.OK, "feed.off"),
        (True, "autodo.example-tailnet.ts.net", None, Status.OK, "feed.up"),
        (True, None, "starting", Status.OK, "feed.starting"),
        (True, None, "no_key", Status.WARN, "feed.no_key"),
        (True, None, "key_refused", Status.WARN, "feed.key_refused"),
        (True, None, "funnel_not_allowed", Status.WARN, "feed.funnel_not_allowed"),
        (True, None, "offline", Status.WARN, "feed.offline"),
    ],
)
def test_calendar_feed_rule(
    public: bool, host: str | None, problem: str | None, status: Status, code: str
) -> None:
    result = calendar_feed(public, host, problem)
    assert result.name == "calendar-feed" and result.status is status
    assert [s.code for s in result.says] == [code]
    if status is Status.WARN:
        assert "https://autodo.now/docs/calendar-feed" in result.hint
