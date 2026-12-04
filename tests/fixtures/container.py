"""A synthetic container: state and mount folders under ``tmp_path``, fake mountinfo and routes.

`autodo run` reads ``/proc/self/mountinfo`` and ``/proc/net/route``; tests point it at these
copies through ``AUTODO_MOUNTINFO`` and ``AUTODO_ROUTES``, and move ``/inbox``, ``/backup``
and ``/shared`` under ``AUTODO_MOUNT_ROOT``.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from autodo.adapters.container.layout import (
    CONTAINER_ENV,
    MOUNT_ROOT_ENV,
    MOUNTINFO_ENV,
    ROUTES_ENV,
    ContainerLayout,
)
from autodo.config import DATA_DIR_ENV

GATEWAY = "172.17.0.1"
_GATEWAY_HEX = "010011AC"  # 172.17.0.1, little-endian as /proc/net/route prints it
ROUTES = (
    "Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\tMetric\tMask\t\tMTU\tWindow\tIRTT\n"
    f"eth0\t00000000\t{_GATEWAY_HEX}\t0003\t0\t0\t0\t00000000\t0\t0\t0\n"
    "eth0\t000011AC\t00000000\t0001\t0\t0\t0\t0000FFFF\t0\t0\t0\n"
)


def mountinfo_line(index: int, point: Path) -> str:
    escaped = str(point).replace(" ", "\\040")
    return f"{100 + index} 1 0:{50 + index} / {escaped} rw,relatime - ext4 /dev/vdb rw\n"


@dataclass
class FakeContainer:
    root: Path

    @property
    def state(self) -> Path:
        return self.root / "state"

    @property
    def mounts(self) -> Path:
        return self.root / "mnt"

    @property
    def mountinfo(self) -> Path:
        return self.root / "mountinfo"

    @property
    def routes(self) -> Path:
        return self.root / "route"

    def mount(self, *points: Path) -> None:
        """Make ``points`` (and ``/``) the container's mount points, creating them as folders."""
        lines = [mountinfo_line(0, Path("/"))]
        for index, point in enumerate(points, start=1):
            point.mkdir(parents=True, exist_ok=True)
            lines.append(mountinfo_line(index, point))
        self.mountinfo.write_text("".join(lines), encoding="utf-8")

    def env(self) -> dict[str, str]:
        return {
            DATA_DIR_ENV: str(self.state),
            MOUNTINFO_ENV: str(self.mountinfo),
            ROUTES_ENV: str(self.routes),
            MOUNT_ROOT_ENV: str(self.mounts),
            CONTAINER_ENV: "1",
        }

    def layout(self) -> ContainerLayout:
        return ContainerLayout.from_env(self.env())


def fake_container(root: Path, *, state_mounted: bool = True) -> FakeContainer:
    container = FakeContainer(root)
    root.mkdir(parents=True, exist_ok=True)
    container.routes.write_text(ROUTES, encoding="ascii")
    container.mounts.mkdir(parents=True, exist_ok=True)
    if state_mounted:
        container.mount(container.state)
    else:
        container.state.mkdir(mode=0o700, parents=True)
        container.mount()
    container.state.chmod(0o700)
    return container
