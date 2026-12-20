"""Finding a service on this computer from the container: order and limits (CON-013, CON-014)."""

from __future__ import annotations

import time

import pytest

from autodo.core.hostservices import BRIDGE, OLLAMA, Endpoint, candidates, find_host
from tests.fixtures.hostprobe import FakeHostProbe


@pytest.mark.spec("CON-013.a")
def test_candidates_in_order() -> None:
    assert candidates("169.254.73.254") == [
        "host.docker.internal",
        "host.containers.internal",
        "169.254.73.254",
        "127.0.0.1",
    ]
    # A request from loopback came from inside the container; a public address isn't local.
    assert candidates("127.0.0.1") == [
        "host.docker.internal",
        "host.containers.internal",
        "127.0.0.1",
    ]
    assert "203.0.113.7" not in candidates("203.0.113.7")
    assert candidates(None)[-1] == "127.0.0.1"


@pytest.mark.spec("CON-013.a")
def test_the_ui_source_address_is_found() -> None:
    probe = FakeHostProbe(open={("169.254.73.254", 1143)})
    assert find_host(BRIDGE, "169.254.73.254", probe) == Endpoint("169.254.73.254", 1143)
    assert find_host(BRIDGE, "172.17.0.1", probe) is None


@pytest.mark.spec("CON-013.b")
def test_the_first_that_answers_wins() -> None:
    probe = FakeHostProbe(
        names={
            "host.docker.internal": ["192.168.65.254"],
            "host.containers.internal": ["10.0.2.2"],
        },
        open={("192.168.65.254", 11434), ("10.0.2.2", 11434), ("127.0.0.1", 11434)},
    )
    assert find_host(OLLAMA, None, probe) == Endpoint("host.docker.internal", 11434)
    probe.open.discard(("192.168.65.254", 11434))
    assert find_host(OLLAMA, None, probe) == Endpoint("host.containers.internal", 11434)


@pytest.mark.spec("CON-013.a")
def test_three_seconds_overall() -> None:
    class Slow(FakeHostProbe):
        def answers(self, address: str, port: int, protocol: str, timeout: float) -> bool:  # type: ignore[override]
            time.sleep(min(timeout, 5))
            return False

    started = time.monotonic()
    assert find_host(BRIDGE, None, Slow(), seconds=0.5) is None
    assert time.monotonic() - started < 2


@pytest.mark.spec("CON-014.a")
def test_only_local_candidates() -> None:
    probe = FakeHostProbe(
        names={"host.docker.internal": ["203.0.113.10"], "host.containers.internal": []},
        open={("203.0.113.10", 1143), ("127.0.0.1", 1143)},
    )
    assert find_host(BRIDGE, None, probe) == Endpoint("127.0.0.1", 1143)
    assert all(address != "203.0.113.10" for address, _, _ in probe.tried)
    # A name that resolves to a mix of local and public addresses is skipped as a whole.
    probe.names["host.docker.internal"] = ["192.168.65.254", "203.0.113.10"]
    probe.open.add(("192.168.65.254", 1143))
    assert find_host(BRIDGE, None, probe) == Endpoint("127.0.0.1", 1143)


@pytest.mark.spec("CON-013.c")
def test_a_bridge_container_next_to_autodo() -> None:
    probe = FakeHostProbe(names={"bridge": ["172.19.0.2"]}, open={("172.19.0.2", 143)})
    assert find_host(BRIDGE, "172.19.0.1", probe) == Endpoint("bridge", 143)
    # Bridge on this computer still comes first, on its own port.
    probe.open.add(("127.0.0.1", 1143))
    assert find_host(BRIDGE, "172.19.0.1", probe) == Endpoint("127.0.0.1", 1143)
    # Only a mail bridge looks for a container next door.
    probe.open.add(("172.19.0.2", 11434))
    assert find_host(OLLAMA, None, probe) is None


@pytest.mark.spec("CON-013.d")
def test_an_ollama_container_next_to_autodo() -> None:
    probe = FakeHostProbe(names={"ollama": ["172.19.0.3"]}, open={("172.19.0.3", 11434)})
    assert find_host(OLLAMA, None, probe) == Endpoint("ollama", 11434)
    probe = FakeHostProbe(
        names={"autodo-ollama": ["172.19.0.3"]}, open={("172.19.0.3", 11434), ("127.0.0.1", 11434)}
    )
    # This computer comes first.
    assert find_host(OLLAMA, None, probe) == Endpoint("127.0.0.1", 11434)
    probe.open.discard(("127.0.0.1", 11434))
    assert find_host(OLLAMA, None, probe) == Endpoint("autodo-ollama", 11434)
