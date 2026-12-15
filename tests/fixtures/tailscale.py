"""A fake ``tailscale`` and ``tailscaled`` that record what they are asked (CAL-009). Synthetic.

``tailscaled`` makes its socket file and waits to be stopped. ``tailscale`` answers
``status --json`` with the device name ``autodo.example-tailnet.ts.net``. A file ``refuse`` in
the folder makes ``up`` refuse the key, echoing it; a file ``no_funnel`` makes ``funnel`` say it
is not allowed.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

HOST = "autodo.example-tailnet.ts.net"

_DAEMON = """#!{python}
import json, os, pathlib, signal, sys, time
here = pathlib.Path(__file__).parent
names = ("HTTPS_PROXY", "HTTP_PROXY", "TS_DEBUG_ALWAYS_USE_DERP")
with (here / "calls.jsonl").open("a") as f:
    f.write(json.dumps({{"prog": "tailscaled", "args": sys.argv[1:],
                        "env": {{k: os.environ.get(k) for k in names}}}}) + "\\n")
sock = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--socket="))
pathlib.Path(sock).write_text("")
signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
while True:
    time.sleep(0.05)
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
