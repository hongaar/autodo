"""The container's storage contract and what Linux says about it (spec CTR-003, design 2 and 4).

``/proc/self/mountinfo`` tells whether a path is a mount point, and ``/proc/net/route`` names the
default gateway. Both paths, and the root of the optional mounts, can be overridden through the
environment so tests can use synthetic copies; production leaves them unset.
"""

from __future__ import annotations

import ipaddress
import os
import re
import socket
import struct
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from autodo.config import DATA_DIR_ENV

CONTAINER_ENV = "AUTODO_CONTAINER"
MOUNTINFO_ENV = "AUTODO_MOUNTINFO"
ROUTES_ENV = "AUTODO_ROUTES"
MOUNT_ROOT_ENV = "AUTODO_MOUNT_ROOT"
RUNTIME_ENV = "AUTODO_RUNTIME"
"""Set by the Windows launcher to ``wslc`` (CTR-005.c); not set by the other runtimes."""
DEFAULT_STATE = Path("/state")
_OCTAL = re.compile(r"\\([0-7]{3})")


def _unescape(field: str) -> str:
    return _OCTAL.sub(lambda m: chr(int(m.group(1), 8)), field)


def mount_points(mountinfo: Path) -> frozenset[Path]:
    """Every mount point listed in a ``mountinfo`` file; empty when it can't be read."""
    try:
        text = mountinfo.read_text(encoding="utf-8")
    except OSError:
        return frozenset()
    points: set[Path] = set()
    for line in text.splitlines():
        fields = line.split()
        if len(fields) >= 5:
            points.add(Path(_unescape(fields[4])))
    return frozenset(points)


def default_gateway(routes: Path) -> str | None:
    """The IPv4 default gateway in a ``/proc/net/route`` file, if there is one."""
    try:
        lines = routes.read_text(encoding="ascii").splitlines()[1:]
    except OSError:
        return None
    for line in lines:
        fields = line.split()
        if len(fields) >= 3 and fields[1] == "00000000" and fields[2] != "00000000":
            try:
                packed = struct.pack("<L", int(fields[2], 16))
            except ValueError:
                continue
            return str(ipaddress.IPv4Address(socket.inet_ntoa(packed)))
    return None


@dataclass(frozen=True)
class ContainerLayout:
    """Where the instance keeps its data in the container, and how to inspect it."""

    state: Path
    backup: Path = Path("/backup")
    shared: Path = Path("/shared")
    mountinfo: Path = Path("/proc/self/mountinfo")
    routes: Path = Path("/proc/net/route")
    runtime: str = ""
    """The runtime the launcher reported (``AUTODO_RUNTIME``), or empty."""

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> ContainerLayout:
        environ = os.environ if env is None else env
        root = Path(environ.get(MOUNT_ROOT_ENV) or "/")
        return cls(
            state=Path(environ.get(DATA_DIR_ENV) or DEFAULT_STATE).expanduser().resolve(),
            backup=root / "backup",
            shared=root / "shared",
            mountinfo=Path(environ.get(MOUNTINFO_ENV) or "/proc/self/mountinfo"),
            routes=Path(environ.get(ROUTES_ENV) or "/proc/net/route"),
            runtime=environ.get(RUNTIME_ENV) or "",
        )

    def is_mount(self, path: Path) -> bool:
        return path in mount_points(self.mountinfo)

    def optional_mount(self, path: Path) -> Path | None:
        """``path`` when it is mounted, else ``None``."""
        return path if self.is_mount(path) else None

    @property
    def backup_mount(self) -> Path | None:
        """``/backup`` when it is mounted; offered as the suggested target (BAK-001.c)."""
        return self.optional_mount(self.backup)

    def gateway(self) -> str | None:
        return default_gateway(self.routes)


def in_container(env: Mapping[str, str] | None = None) -> bool:
    return (os.environ if env is None else env).get(CONTAINER_ENV) == "1"
