"""The instance's own certificate authority (CTR-004.a, CTR-004.b)."""

from __future__ import annotations

import ipaddress
import stat
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import ec

from autodo.adapters.tls import TlsFiles, certificate_names, ensure_tls, fingerprint, load_cert

HOSTNAMES = ["autodo.example.com", "192.168.1.20"]


class Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 12, 2, 9, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now


def _mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


def _signed_by(cert: x509.Certificate, ca: x509.Certificate) -> bool:
    public = ca.public_key()
    assert isinstance(public, ec.EllipticCurvePublicKey)
    try:
        cert.verify_directly_issued_by(ca)
    except (ValueError, TypeError):
        return False
    return True


@pytest.mark.spec("CTR-004.a")
def test_first_start_creates_ca_and_certificate(tmp_path: Path) -> None:
    clock = Clock()
    state = ensure_tls(tmp_path / "tls", HOSTNAMES, clock)

    files = state.files
    for path in (files.ca_cert, files.ca_key, files.server_cert, files.server_key):
        assert path.is_file(), path
    assert _mode(files.ca_key) == 0o600
    assert _mode(files.server_key) == 0o600
    assert _mode(tmp_path / "tls") == 0o700
    ca, server = load_cert(files.ca_cert), load_cert(files.server_cert)
    assert ca.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
    assert _signed_by(server, ca)
    assert certificate_names(server) == {
        "localhost",
        "127.0.0.1",
        "::1",
        "autodo.example.com",
        "192.168.1.20",
    }
    san = server.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    assert ipaddress.ip_address("192.168.1.20") in san.get_values_for_type(x509.IPAddress)
    assert server.not_valid_after_utc - clock.now <= timedelta(days=397)
    assert state.ca_created and state.server_issued
    assert state.fingerprint == fingerprint(ca)


@pytest.mark.spec("CTR-004.b")
def test_restart_keeps_the_ca_and_renews_when_needed(tmp_path: Path) -> None:
    clock = Clock()
    directory = tmp_path / "tls"
    first = ensure_tls(directory, HOSTNAMES, clock)
    files = TlsFiles(directory)
    ca_pem, ca_key = files.ca_cert.read_bytes(), files.ca_key.read_bytes()

    def server_pem() -> bytes:
        return files.server_cert.read_bytes()

    original = server_pem()

    # unchanged names, plenty of time left: nothing new
    clock.now += timedelta(days=100)
    again = ensure_tls(directory, list(reversed(HOSTNAMES)), clock)
    assert not again.ca_created and not again.server_issued
    assert server_pem() == original

    # the names change: a new server certificate from the same CA
    renamed = ensure_tls(directory, ["nas.example.com"], clock)
    assert renamed.server_issued and not renamed.ca_created
    after_rename = server_pem()
    assert after_rename != original
    assert "nas.example.com" in certificate_names(load_cert(files.server_cert))
    assert "autodo.example.com" not in certificate_names(load_cert(files.server_cert))

    # under 30 days left: reissued again
    clock.now = load_cert(files.server_cert).not_valid_after_utc - timedelta(days=29)
    renewed = ensure_tls(directory, ["nas.example.com"], clock)
    assert renewed.server_issued
    assert server_pem() != after_rename
    assert load_cert(files.server_cert).not_valid_after_utc > clock.now + timedelta(days=300)

    assert files.ca_cert.read_bytes() == ca_pem
    assert files.ca_key.read_bytes() == ca_key
    assert renewed.fingerprint == first.fingerprint
    assert _signed_by(load_cert(files.server_cert), load_cert(files.ca_cert))
