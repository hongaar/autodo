"""A fake ``tailscale`` and ``tailscaled`` that record what they are asked (CAL-009). Synthetic.

``tailscaled`` serves its local API on its socket and waits to be stopped. It logs every call to
it and answers ``404``, except ``/fake/forward``, which plays a tailnet device: like the real one in
userspace networking mode, it dials the loopback port from its own process, sends the bytes it was
given, and answers with the start of the reply (CAL-014); and ``/fake/egress``, which plays its own
connections out: it dials the proxy in ``HTTPS_PROXY`` from the same process (CAL-014.f).
``tailscale`` answers ``status --json`` with the device name ``autodo.example-tailnet.ts.net``. A
file ``refuse`` in the folder makes ``up`` refuse the key, echoing it; a file ``no_funnel`` makes
``funnel`` say it is not allowed.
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

_DAEMON = """#!{python}
import http.server, json, os, pathlib, signal, socket, socketserver, sys, urllib.parse
here = pathlib.Path(__file__).parent
names = ("HTTPS_PROXY", "HTTP_PROXY", "TS_DEBUG_ALWAYS_USE_DERP")
with (here / "calls.jsonl").open("a") as f:
    f.write(json.dumps({{"prog": "tailscaled", "args": sys.argv[1:],
                        "env": {{k: os.environ.get(k) for k in names}}}}) + "\\n")
sock = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--socket="))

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
import json, pathlib, sys
here = pathlib.Path(__file__).parent
args = [a for a in sys.argv[1:] if not a.startswith("--socket=")]
with (here / "calls.jsonl").open("a") as f:
    f.write(json.dumps({{"prog": "tailscale", "args": args}}) + "\\n")
if args[0] == "up":
    key_file = next(a for a in args if a.startswith("--auth-key=file:")).split(":", 1)[1]
    key = pathlib.Path(key_file).read_text()
    with (here / "keys").open("a") as f:
        f.write(key + "\\n")
    if (here / "refuse").exists():
        print("backend error: invalid key: " + key + " not valid", file=sys.stderr)
        sys.exit(1)
if args[0] == "funnel" and "off" not in args and (here / "no_funnel").exists():
    print('Funnel not available; "funnel" node attribute not set. See the tailnet policy.',
          file=sys.stderr)
    sys.exit(1)
if args[0] == "status":
    print(json.dumps({{"Self": {{"DNSName": "{host}."}}}}))
"""


class FakeTailscale:
    def __init__(self, folder: Path) -> None:
        self.bin = folder / "fake-tailscale"
        self.bin.mkdir(parents=True)
        self.state = folder / "tailscale-state"
        for name, text in (("tailscaled", _DAEMON), ("tailscale", _CLI)):
            script = self.bin / name
            script.write_text(text.format(python=sys.executable, host=HOST))
            script.chmod(0o755)

    def calls(self, prog: str = "tailscale") -> list[dict[str, Any]]:
        log = self.bin / "calls.jsonl"
        if not log.exists():
            return []
        found = [json.loads(line) for line in log.read_text().splitlines()]
        return [c for c in found if c["prog"] == prog]

    def commands(self) -> list[list[str]]:
        return [c["args"] for c in self.calls()]

    def keys(self) -> list[str]:
        file = self.bin / "keys"
        return file.read_text().splitlines() if file.exists() else []

    def refuse_keys(self) -> None:
        (self.bin / "refuse").write_text("")

    def no_funnel(self) -> None:
        (self.bin / "no_funnel").write_text("")

    def forward(self, port: int, send: bytes) -> bytes:
        """What a tailnet device gets back when it sends ``send`` to the loopback ``port``."""
        return self._ask("/fake/forward", port=port, send=send.decode("latin-1"))

    def egress(self, send: bytes) -> bytes:
        """What ``tailscaled`` gets back when it sends ``send`` to its own proxy."""
        return self._ask("/fake/egress", send=send.decode("latin-1"))

    def _ask(self, path: str, **query: object) -> bytes:
        api = _LocalApi(self.api_socket())
        try:
            api.request("GET", f"{path}?{urllib.parse.urlencode(query)}")
            return api.getresponse().read()
        finally:
            api.close()

    def api_socket(self) -> Path:
        (daemon,) = self.calls("tailscaled")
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
