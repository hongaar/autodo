"""A fake ``tailscale`` and ``tailscaled`` that record what they are asked (CAL-009). Synthetic.

``tailscaled`` serves its local API on its socket and waits to be stopped. It logs every call to
it and answers ``404``, except ``/fake/forward``, which plays a tailnet device: like the real one in
userspace networking mode, it dials the loopback port from its own process, sends the bytes it was
given, and answers with the start of the reply (CAL-014); and ``/fake/egress``, which plays its own
connections out: it dials the proxy in ``HTTPS_PROXY`` from the same process (CAL-014.f).
``tailscale`` answers ``status --json`` with the name it was brought up with, such as
``autodo.example-tailnet.ts.net``; each call is recorded with that device. A
file ``refuse`` in the folder makes ``up`` refuse the key, echoing it; a file ``no_funnel`` makes
``funnel`` say it is not allowed. ``up`` with a key signs the device in, which its state folder
keeps; without a key it works for a signed-in device, unless there is a file ``forgotten`` or
``no_network``. With a file ``silent``, ``up`` waits until ``tailscaled`` is gone.
"""

from __future__ import annotations

import http.client
import json
import socket
import sys
import urllib.parse
from pathlib import Path
from typing import Any

HOST = "autodo.example-tailnet.ts.net"
"""The device that opens the app on the tailnet (WEB-006)."""
FEED_HOST = "autodo-feed.example-tailnet.ts.net"
"""The device that publishes the calendar feed (CAL-009)."""

_DAEMON = """#!{python}
import http.server, json, os, pathlib, signal, socket, socketserver, sys, urllib.parse
here = pathlib.Path(__file__).parent
names = ("HTTPS_PROXY", "HTTP_PROXY", "TS_DEBUG_ALWAYS_USE_DERP")
with (here / "calls.jsonl").open("a") as f:
    f.write(json.dumps({{"prog": "tailscaled", "args": sys.argv[1:],
                        "env": {{k: os.environ.get(k) for k in names}}}}) + "\\n")
sock = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--socket="))
state = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--statedir="))
pathlib.Path(sock).with_name("statedir").write_text(state)

class LocalApi(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        query = urllib.parse.parse_qs(url.query)
        if url.path == "/fake/forward":
            self.forward(int(query["port"][0]), query["send"][0].encode("latin-1"))
            return
        if url.path == "/fake/egress":
            proxy = urllib.parse.urlsplit(os.environ["HTTPS_PROXY"])
            self.dial(proxy.hostname, proxy.port, query["send"][0].encode("latin-1"))
            return
        with (here / "whois.jsonl").open("a") as f:
            seen = {{"path": url.path, "addr": query.get("addr", [""])[0]}}
            f.write(json.dumps(seen) + "\\n")
        self.answer(404, "no match for IP:port")

    def forward(self, port, send):
        self.dial("127.0.0.1", port, send)  # where userspace networking hands a tailnet device

    def dial(self, host, port, send):
        reply = b""
        try:
            with socket.create_connection((host, port), timeout=5) as sock:
                sock.sendall(send)
                reply = sock.recv(100)
        except OSError:
            pass
        self.answer(200, reply.decode("latin-1"))

    def answer(self, status, body):
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def address_string(self):
        return "local"

    def log_message(self, *args):
        pass

class Server(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True

server = Server(sock, LocalApi)
signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
server.serve_forever(0.05)
"""

_CLI = """#!{python}
import json, pathlib, socket, sys, time
here = pathlib.Path(__file__).parent
args = [a for a in sys.argv[1:] if not a.startswith("--socket=")]
sock = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--socket="))
name = pathlib.Path(sock).with_name("name")
if args[0] == "up":
    name.write_text(next(a.split("=", 1)[1] for a in args if a.startswith("--hostname=")))
with (here / "calls.jsonl").open("a") as f:
    f.write(json.dumps({{"prog": "tailscale", "args": args, "device": name.read_text()}}) + "\\n")
if args[0] == "up" and (here / "silent").exists():
    (here / "waiting").write_text("")
    while True:
        with socket.socket(socket.AF_UNIX) as probe:
            if probe.connect_ex(sock):
                sys.exit("tailscaled is gone")
        time.sleep(0.05)
signed_in = pathlib.Path(pathlib.Path(sock).with_name("statedir").read_text()) / "tailscaled.state"
if args[0] == "up" and not any(a.startswith("--auth-key=") for a in args):
    if (here / "no_network").exists():
        print("timeout waiting for Tailscale service to enter a Running state", file=sys.stderr)
        sys.exit(1)
    if (here / "forgotten").exists() or not signed_in.exists():
        print("To authenticate, visit:\\n\\n\\thttps://login.tailscale.com/a/0123", file=sys.stderr)
        sys.exit(1)
elif args[0] == "up":
    key_file = next(a for a in args if a.startswith("--auth-key=file:")).split(":", 1)[1]
    key = pathlib.Path(key_file).read_text()
    with (here / "keys").open("a") as f:
        f.write(key + "\\n")
    if (here / "refuse").exists():
        print("backend error: invalid key: " + key + " not valid", file=sys.stderr)
        sys.exit(1)
    signed_in.write_text("{{}}")
if args[0] == "funnel" and "off" not in args and (here / "no_funnel").exists():
    print('Funnel not available; "funnel" node attribute not set. See the tailnet policy.',
          file=sys.stderr)
    sys.exit(1)
if args[0] == "status":
    print(json.dumps({{"Self": {{"DNSName": name.read_text() + ".example-tailnet.ts.net."}}}}))
"""


class FakeTailscale:
    def __init__(self, folder: Path) -> None:
        self.bin = folder / "fake-tailscale"
        self.bin.mkdir(parents=True)
        self.root = folder / "tailscale-root"
        for name, text in (("tailscaled", _DAEMON), ("tailscale", _CLI)):
            script = self.bin / name
            script.write_text(text.format(python=sys.executable))
            script.chmod(0o755)

    def calls(self, prog: str = "tailscale") -> list[dict[str, Any]]:
        log = self.bin / "calls.jsonl"
        if not log.exists():
            return []
        found = [json.loads(line) for line in log.read_text().splitlines()]
        return [c for c in found if c["prog"] == prog]

    def commands(self, device: str | None = None) -> list[list[str]]:
        """What ``tailscale`` was asked, for one device or all."""
        return [c["args"] for c in self.calls() if device in (None, c["device"])]

    def keys(self) -> list[str]:
        file = self.bin / "keys"
        return file.read_text().splitlines() if file.exists() else []

    def refuse_keys(self) -> None:
        (self.bin / "refuse").write_text("")

    def forget(self) -> None:
        """Tailscale no longer knows the device: it needs the key."""
        (self.bin / "forgotten").write_text("")

    def silence(self) -> Path:
        """``up`` gets no answer; the file returned appears once it waits for one."""
        (self.bin / "silent").write_text("")
        return self.bin / "waiting"

    def network(self, up: bool) -> None:
        """Whether ``up`` without a key reaches Tailscale."""
        if up:
            (self.bin / "no_network").unlink()
        else:
            (self.bin / "no_network").write_text("")

    def no_funnel(self) -> None:
        (self.bin / "no_funnel").write_text("")

    def forward(self, port: int, send: bytes, device: str | None = None) -> bytes:
        """What a tailnet device gets back when it sends ``send`` to the loopback ``port`` through
        this device, or through the only one that ran."""
        return self._ask("/fake/forward", device, port=port, send=send.decode("latin-1"))

    def egress(self, send: bytes) -> bytes:
        """What ``tailscaled`` gets back when it sends ``send`` to its own proxy."""
        return self._ask("/fake/egress", None, send=send.decode("latin-1"))

    def _ask(self, path: str, device: str | None, **query: object) -> bytes:
        api = _LocalApi(self.api_socket(device))
        try:
            api.request("GET", f"{path}?{urllib.parse.urlencode(query)}")
            return api.getresponse().read()
        finally:
            api.close()

    def daemons(self, device: str | None = None) -> list[dict[str, Any]]:
        """Each start of ``tailscaled``, for one device or all."""
        folder = {None: "", "autodo": "tailscale", "autodo-feed": "tailscale-feed"}[device]
        return [
            d
            for d in self.calls("tailscaled")
            if not folder or f"--statedir={self.root / folder}" in d["args"]
        ]

    def api_socket(self, device: str | None = None) -> Path:
        *_, daemon = self.daemons(device)  # the newest
        return Path(next(a.split("=", 1)[1] for a in daemon["args"] if a.startswith("--socket=")))

    def asked(self) -> list[dict[str, str]]:
        """The calls to the local API, oldest first."""
        log = self.bin / "whois.jsonl"
        if not log.exists():
            return []
        return [json.loads(line) for line in log.read_text().splitlines()]


class _LocalApi(http.client.HTTPConnection):
    def __init__(self, path: Path) -> None:
        super().__init__("local-tailscaled.sock", timeout=10)
        self.path = path

    def connect(self) -> None:
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.connect(str(self.path))
        self.sock = sock
