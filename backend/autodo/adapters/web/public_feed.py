"""The feed-only listener (CAL-005, CAL-006; constitution P1's one exception).

A second, tiny server that answers any client, but only ``GET /feed/<token>.ics`` for a user whose
public feed is on. It has no session, no static files, no API and no page of the app: everything
else is a bare ``404``. It runs only while some user has the public feed on, and follows every
change of that.

As the internet's one door it stays narrow (CAL-015): it keeps nothing for a made-up link, never
redirects, takes no name from the client, closes a connection that is slow to ask, and holds at
most a few at once.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import PlainTextResponse, Response
from starlette.routing import Route
from uvicorn.protocols.http.h11_impl import H11Protocol

from autodo.adapters.net.tailscale import TailscalePublisher
from autodo.calendar_feed import token_hash
from autodo.settings.calendar import PUBLIC_PORT_DEFAULT, PUBLIC_PORT_SETTING

if TYPE_CHECKING:
    from autodo.instance import Instance

log = logging.getLogger(__name__)

PER_HOUR = 60
"""Fetches per token per hour before ``429`` (CAL-006)."""
FEED_PATH = "/feed/{name}"
REQUEST_SECONDS = 10.0
"""How long a connection may take to send a whole request (CAL-015)."""
CONNECTIONS = 16
"""Open connections at most; beyond them ``503`` (CAL-015)."""
BIND_SECONDS = 5.0
RETRY_SECONDS = 30.0
"""When the port is held by another program, how soon to try it again."""
RECONNECT_SECONDS = 30.0
"""After a restart, how soon to try Tailscale again while autodo is locked: the network of a machine
that just started may come up later than autodo."""
HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'none'",
}
"""On every answer: nothing to sniff, keep, refer or run (CAL-015)."""


def _bare(status: int) -> Response:
    return PlainTextResponse(str(status), status, headers=HEADERS)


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
            for old in [k for k, s in self._seen.items() if s[-1] <= now - timedelta(hours=1)]:
                del self._seen[old]
            seen = self._seen[key]
            while seen and seen[0] <= now - timedelta(hours=1):
                seen.popleft()
            if len(seen) >= self.limit:
                return False
            seen.append(now)
            return True

    def __len__(self) -> int:
        with self._lock:
            return len(self._seen)


def feed_app(instance: Instance) -> Starlette:
    """The listener's app: one route; any other path ``404``, another method on it ``405``."""
    limit = RateLimit(instance.clock)

    def base() -> str:
        # Links lead to the app on the tailnet, never a name the client sent (CAL-015).
        published = instance.calendar.published()
        if published.tailnet_url:
            return published.tailnet_url
        return f"https://{published.feed_host}" if published.feed_host else ""

    async def feed(request: Request) -> Response:
        if request.method != "GET":
            return _bare(405)
        name = str(request.path_params["name"])
        if not name.endswith(".ics") or not instance.unlocked:
            return _bare(404)
        token = name.removesuffix(".ics")
        # Only a public feed's token is counted: a made-up one leaves nothing behind (CAL-015).
        if not await asyncio.to_thread(instance.calendar.is_public, token):
            return _bare(404)
        if not limit.allow(token_hash(token)):
            return _bare(429)
        client = request.client.host if request.client else None
        found = await asyncio.to_thread(instance.calendar.fetch, token, client, base(), True)
        if found is None:
            return _bare(404)
        return Response(found, media_type="text/calendar; charset=utf-8", headers=HEADERS)

    async def nothing(request: Request, exc: Exception) -> Response:
        return _bare(404)

    app = Starlette(
        routes=[Route(FEED_PATH, feed, methods=["GET", "HEAD", "POST", "PUT", "DELETE", "PATCH"])],
        exception_handlers={404: nothing, 500: nothing},
    )
    app.router.redirect_slashes = False  # a redirect would echo the client's Host (CAL-015)
    app.state.limit = limit
    return app


class _Prompt(H11Protocol):
    """Closes a connection that hasn't sent a whole request in time (CAL-015).

    uvicorn's keep-alive timeout starts only after a first answer, and stops on any byte, so a
    client could otherwise hold a half-sent request open for ever.
    """

    _deadline: asyncio.TimerHandle | None = None

    def connection_made(self, transport: asyncio.Transport) -> None:  # type: ignore[override]
        super().connection_made(transport)
        self._arm()

    def on_response_complete(self) -> None:
        super().on_response_complete()
        self._arm()

    def connection_lost(self, exc: Exception | None) -> None:
        if self._deadline is not None:
            self._deadline.cancel()
        super().connection_lost(exc)

    def _arm(self) -> None:
        if self._deadline is not None:
            self._deadline.cancel()
        self._deadline = self.loop.call_later(REQUEST_SECONDS, self._too_slow)

    def _too_slow(self) -> None:
        cycle = self.cycle  # None until a first request
        asking = bool(cycle) and not cycle.response_complete
        if not asking and not self.transport.is_closing():
            self.transport.close()


def _run(server: uvicorn.Server) -> None:
    with contextlib.suppress(SystemExit):  # uvicorn exits when it can't bind; the listener retries
        server.run()


class PublicFeedListener:
    """Runs the feed-only listener while any user's public feed is on (CAL-005.a, CAL-005.b).

    It binds the container's loopback only, and Tailscale publishes it with Funnel (CAL-009).
    """

    def __init__(
        self,
        instance: Instance,
        host: str = "127.0.0.1",
        publisher: TailscalePublisher | None = None,
        app_port: int | None = None,
    ) -> None:
        self.instance = instance
        self.host = host
        self.app_port = app_port
        """The app's own port, which Tailscale serves to the tailnet when asked (WEB-006)."""
        self.publisher = publisher or TailscalePublisher(instance.paths.root)
        self.publisher.feed.on_change = self._audit
        instance.calendar.published = self.publisher.state
        self._server: uvicorn.Server | None = None
        self._thread: threading.Thread | None = None
        self._port: int | None = None
        self._key: str | None = None
        self._publishing: threading.Thread | None = None
        self._retry: threading.Timer | None = None
        self._stopping = threading.Event()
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

    @property
    def connections(self) -> int:
        """How many connections are open now (CAL-015)."""
        server = self._server
        return len(server.server_state.connections) if server is not None else 0

    def sync(self) -> None:
        """Start, restart on another port or key, or stop the listener and Tailscale, as the public
        feeds and "Open on your tailnet" now ask (CAL-005, CAL-009, WEB-006)."""
        with self._lock:
            instance = self.instance
            calendar = instance.calendar
            unlocked = instance.unlocked
            want = unlocked and calendar.any_public() and not calendar.paused()
            port = self.port() if want else None
            tailnet = unlocked and instance.claimed() and instance.settings.tailnet
            app = self.app_port if tailnet else None
            key = calendar.tailscale_key() if (want or tailnet) else None
            if self._server is not None and port != self._port:
                self._stop()
            if port is not None and self._server is None:
                self._start(port)
            feed = port if self._server is not None else None
            if key is not None and (feed is not None or app is not None):
                if key != self._key or not self.publisher.serves(feed, app):
                    self._key = key
                    self._publish(key, feed, app)
            elif self._key is not None or self.publisher.running:
                self._key = None
                self.publisher.stop()

    def reconnect(self) -> None:
        """After a start: open the app on the tailnet again while autodo is locked, so that someone
        away from home can log in (WEB-009.a). In the background, until it is up or someone logs in;
        from then on :meth:`sync` decides."""
        instance = self.instance
        port = self.app_port
        if port is None or instance.unlocked:
            return
        if not (instance.claimed() and instance.settings.tailnet):
            return

        def run() -> None:
            while not instance.unlocked and self.publisher.app.reconnect(port):
                if self._stopping.wait(RECONNECT_SECONDS):
                    return

        self._publishing = threading.Thread(target=run, name="tailscale-reconnect", daemon=True)
        self._publishing.start()

    def _publish(self, key: str, feed: int | None, app: int | None) -> None:
        """Bring Tailscale up in the background: an answer to the switch doesn't wait for it."""
        thread = threading.Thread(
            target=self.publisher.start,
            args=(key, feed, app),
            name="public-feed-tailscale",
            daemon=True,
        )
        thread.start()
        self._publishing = thread

    def wait(self, timeout: float = 30) -> None:
        """Until Tailscale is up or failed (tests and shutdown)."""
        if self._publishing is not None:
            self._publishing.join(timeout)

    def stop(self) -> None:
        self._stopping.set()
        self.publisher.interrupt()
        with self._lock:
            if self._retry is not None:
                self._retry.cancel()
                self._retry = None
            self.wait()
            self.publisher.close()
            self._key = None
            self._stop()

    def _start(self, port: int) -> None:
        config = uvicorn.Config(
            feed_app(self.instance),
            host=self.host,
            port=port,
            http=_Prompt,
            ws="none",
            limit_concurrency=CONNECTIONS + 1,  # uvicorn counts the asking one too
            h11_max_incomplete_event_size=16 * 1024,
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
        thread = threading.Thread(target=_run, args=(server,), name="public-feed", daemon=True)
        thread.start()
        # Funnel goes on only once the port is ours: else it would forward to whoever holds it.
        deadline = time.monotonic() + BIND_SECONDS
        while not server.started and thread.is_alive() and time.monotonic() < deadline:
            time.sleep(0.01)
        if not server.started:
            server.should_exit = True
            thread.join(timeout=10)
            log.warning("the public calendar feed could not listen on port %s", port)
            self._retry = threading.Timer(RETRY_SECONDS, self._again)
            self._retry.daemon = True
            self._retry.start()
            return
        self._server, self._thread, self._port = server, thread, port
        log.info("the public calendar feed listens on port %s", port)

    def _again(self) -> None:
        with self._lock:
            if self._retry is None:
                return  # stopped meanwhile
            self._retry = None
        self.sync()

    def _stop(self) -> None:
        if self._server is None:
            return
        self._server.should_exit = True
        if self._thread is not None:
            self._thread.join(timeout=10)
        self._server, self._thread, self._port = None, None, None
        log.info("the public calendar feed stopped")
