"""A fake ``tailscale`` and ``tailscaled`` that record what they are asked (CAL-009). Synthetic.

``tailscaled`` serves its local API on its socket and waits to be stopped: ``whois`` names the
client addresses in the file ``tailnet`` (``127.0.0.1:50001 laptop`` per line) as tailnet devices,
answers ``404`` for any other, and ``500`` while a file ``whois_fails`` exists (CAL-014).
``tailscale`` answers ``status --json`` with the device name ``autodo.example-tailnet.ts.net``. A
file ``refuse`` in the folder makes ``up`` refuse the key, echoing it; a file ``no_funnel`` makes
``funnel`` say it is not allowed.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

HOST = "autodo.example-tailnet.ts.net"

_DAEMON = """#!{python}
import http.server, json, os, pathlib, signal, socketserver, sys, urllib.parse
here = pathlib.Path(__file__).parent
names = ("HTTPS_PROXY", "HTTP_PROXY", "TS_DEBUG_ALWAYS_USE_DERP")
with (here / "calls.jsonl").open("a") as f:
    f.write(json.dumps({{"prog": "tailscaled", "args": sys.argv[1:],
                        "env": {{k: os.environ.get(k) for k in names}}}}) + "\\n")
sock = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--socket="))

class LocalApi(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        addr = urllib.parse.parse_qs(url.query).get("addr", [""])[0]
        with (here / "whois.jsonl").open("a") as f:
            seen = {{"path": url.path, "addr": addr, "host": self.headers["Host"]}}
            f.write(json.dumps(seen) + "\\n")
        known = here / "tailnet"
        lines = known.read_text().splitlines() if known.exists() else []
        peers = dict(line.split() for line in lines)
        if (here / "whois_fails").exists():
            self.answer(500, "backend error")
        elif url.path == "/localapi/v0/whois" and addr in peers:
            self.answer(200, json.dumps({{"Node": {{"ComputedName": peers[addr]}}}}))
        else:
            self.answer(404, "no match for IP:port")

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

    def on_tailnet(self, client: str, device: str) -> None:
        """Name the loopback client ``client`` (``127.0.0.1:50001``) as a tailnet ``device``."""
        with (self.bin / "tailnet").open("a") as f:
            f.write(f"{client} {device}\n")

    def whois_fails(self) -> None:
        (self.bin / "whois_fails").write_text("")

    def asked(self) -> list[dict[str, str]]:
        """The local API ``whois`` calls, oldest first."""
        log = self.bin / "whois.jsonl"
        if not log.exists():
            return []
        return [json.loads(line) for line in log.read_text().splitlines()]
