"""The feed-only listener (CAL-005, CAL-006; constitution P1's one exception).

A second, tiny server that answers any client, but only ``GET /feed/<token>.ics`` for a user whose
public feed is on. It has no session, no static files, no API and no page of the app: everything
else is a bare ``404``. It runs only while some user has the public feed on, and follows every
change of that.
"""

from __future__ import annotations

import asyncio
import logging
import threading
from collections import defaultdict, deque
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import PlainTextResponse, Response
from starlette.routing import Route

from autodo.adapters.net.tailscale import TailscalePublisher
from autodo.settings.calendar import PUBLIC_PORT_DEFAULT, PUBLIC_PORT_SETTING

if TYPE_CHECKING:
    from autodo.instance import Instance

log = logging.getLogger(__name__)

PER_HOUR = 60
"""Fetches per token per hour before ``429`` (CAL-006)."""
FEED_PATH = "/feed/{name}"


def _bare(status: int) -> Response:
    return PlainTextResponse(str(status), status)


class RateLimit:
    """At most ``limit`` fetches per key in the last hour, in memory (design D3)."""

    def __init__(self, clock: Callable[[], datetime], limit: int = PER_HOUR) -> None:
        self.clock = clock
        self.limit = limit
        self._seen: dict[str, deque[datetime]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = self.clock()
        with self._lock:
            seen = self._seen[key]
            while seen and seen[0] <= now - timedelta(hours=1):
                seen.popleft()
            if len(seen) >= self.limit:
                return False
            seen.append(now)
            return True


def feed_app(instance: Instance, base: Callable[[Request], str] | None = None) -> Starlette:
    """The listener's app: one route; any other path ``404``, another method on it ``405``."""
    limit = RateLimit(instance.clock)

    def app_base(request: Request) -> str:
        # Links in the feed lead to the app itself, on the same host without the feed's port.
        return f"https://{request.url.hostname}" if request.url.hostname else ""

    async def feed(request: Request) -> Response:
        if request.method != "GET":
            return _bare(405)
        name = str(request.path_params["name"])
        if not name.endswith(".ics") or not instance.unlocked:
            return _bare(404)
        token = name.removesuffix(".ics")
        if not limit.allow(token):
            return _bare(429)
        client = request.client.host if request.client else None
        found = await asyncio.to_thread(
            instance.calendar.fetch, token, client, (base or app_base)(request), True
        )
        if found is None:
            return _bare(404)
        return Response(found, media_type="text/calendar; charset=utf-8")

    async def nothing(request: Request, exc: Exception) -> Response:
        return _bare(404)

    return Starlette(
        routes=[Route(FEED_PATH, feed, methods=["GET", "HEAD", "POST", "PUT", "DELETE", "PATCH"])],
        exception_handlers={404: nothing, 500: nothing},
    )


class PublicFeedListener:
    """Runs the feed-only listener while any user's public feed is on (CAL-005.a, CAL-005.b).

    It binds the container's loopback only, and Tailscale publishes it with Funnel (CAL-009).
    """

    def __init__(
        self,
        instance: Instance,
        host: str = "127.0.0.1",
        publisher: TailscalePublisher | None = None,
    ) -> None:
        self.instance = instance
        self.host = host
        self.publisher = publisher or TailscalePublisher(instance.paths.root / "tailscale")
        self.publisher.on_change = self._audit
        instance.calendar.published = self.publisher.state
        self._server: uvicorn.Server | None = None
        self._thread: threading.Thread | None = None
        self._port: int | None = None
        self._key: str | None = None
        self._publishing: threading.Thread | None = None
        self._lock = threading.Lock()

    def _audit(self, code: str, host: str | None) -> None:
        self.instance.record("system", "calendar", code, {"host": host or ""})

    def port(self) -> int:
        with self.instance.store.session() as session:
            found = session.get_setting(PUBLIC_PORT_SETTING)
        try:
            return int(found) if found else PUBLIC_PORT_DEFAULT
        except ValueError:
            return PUBLIC_PORT_DEFAULT

    @property
    def running(self) -> bool:
        return self._server is not None

    def sync(self) -> None:
        """Start, restart on another port or key, or stop, as the public feeds now ask."""
        with self._lock:
            calendar = self.instance.calendar
            want = self.instance.unlocked and calendar.any_public() and not calendar.paused()
            port = self.port() if want else None
            key = self.instance.calendar.tailscale_key() if want else None
            if self._server is not None and port != self._port:
                self._stop()
            if port is not None and self._server is None:
                self._start(port)
            if port is not None and key is not None:
                if key != self._key or not self.publisher.running:
                    self._key = key
                    self._publish(key, port)
            elif self._key is not None or self.publisher.running:
                self._key = None
                self.publisher.stop()

    def _publish(self, key: str, port: int) -> None:
        """Bring Tailscale up in the background: an answer to the switch doesn't wait for it."""
        thread = threading.Thread(
            target=self.publisher.start, args=(key, port), name="public-feed-tailscale", daemon=True
        )
        thread.start()
        self._publishing = thread

    def wait(self, timeout: float = 30) -> None:
        """Until Tailscale is up or failed (tests and shutdown)."""
        if self._publishing is not None:
            self._publishing.join(timeout)

    def stop(self) -> None:
        with self._lock:
            self.wait()
            self.publisher.stop()
            self._key = None
            self._stop()

    def _start(self, port: int) -> None:
        config = uvicorn.Config(
            feed_app(self.instance),
            host=self.host,
            port=port,
            proxy_headers=False,
            server_header=False,
            date_header=False,
            forwarded_allow_ips="",
            log_level="warning",
            access_log=False,
            log_config=None,
            lifespan="off",
        )
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, name="public-feed", daemon=True)
        thread.start()
        self._server, self._thread, self._port = server, thread, port
        log.info("the public calendar feed listens on port %s", port)

    def _stop(self) -> None:
        if self._server is None:
            return
        self._server.should_exit = True
        if self._thread is not None:
            self._thread.join(timeout=10)
        self._server, self._thread, self._port = None, None, None
        log.info("the public calendar feed stopped")
