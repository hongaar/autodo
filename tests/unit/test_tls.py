"""The instance's own certificate authority (CTR-004.a, CTR-004.b, CTR-010)."""

from __future__ import annotations

import ipaddress
import stat
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from cryptography.x509.verification import PolicyBuilder, Store, VerificationError

from autodo.adapters.tls import TlsFiles, certificate_names, ensure_tls, fingerprint, load_cert

HOSTNAMES = ["autodo.home.arpa", "192.168.1.20"]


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
        "autodo.home.arpa",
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
    renamed = ensure_tls(directory, ["nas.local"], clock)
    assert renamed.server_issued and not renamed.ca_created
    after_rename = server_pem()
    assert after_rename != original
    assert "nas.local" in certificate_names(load_cert(files.server_cert))
    assert "autodo.home.arpa" not in certificate_names(load_cert(files.server_cert))

    # under 30 days left: reissued again
    clock.now = load_cert(files.server_cert).not_valid_after_utc - timedelta(days=29)
    renewed = ensure_tls(directory, ["nas.local"], clock)
    assert renewed.server_issued
    assert server_pem() != after_rename
    assert load_cert(files.server_cert).not_valid_after_utc > clock.now + timedelta(days=300)

    assert files.ca_cert.read_bytes() == ca_pem
    assert files.ca_key.read_bytes() == ca_key
    assert renewed.fingerprint == first.fingerprint
    assert _signed_by(load_cert(files.server_cert), load_cert(files.ca_cert))


def _sign(files: TlsFiles, name: str, now: datetime) -> x509.Certificate:
    """A leaf for ``name`` signed with the CA key, as someone holding a leaked key would."""
    ca = load_cert(files.ca_cert)
    ca_key = serialization.load_pem_private_key(files.ca_key.read_bytes(), password=None)
    assert isinstance(ca_key, ec.EllipticCurvePrivateKey)
    key = ec.generate_private_key(ec.SECP256R1())
    try:
        alt: x509.GeneralName = x509.IPAddress(ipaddress.ip_address(name))
    except ValueError:
        alt = x509.DNSName(name)
    return (
        x509.CertificateBuilder()
        .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)]))
        .issuer_name(ca.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=90))
        .add_extension(x509.SubjectAlternativeName([alt]), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False
        )
        .sign(ca_key, hashes.SHA256())
    )


def _verifies(ca: x509.Certificate, leaf: x509.Certificate, name: str, now: datetime) -> bool:
    """Whether a client that trusts only ``ca`` accepts ``leaf`` for ``name``."""
    try:
        subject: x509.verification.Subject = x509.IPAddress(ipaddress.ip_address(name))  # pyright: ignore[reportAssignmentType]
    except ValueError:
        subject = x509.DNSName(name)  # pyright: ignore[reportAssignmentType]
    verifier = PolicyBuilder().store(Store([ca])).time(now).build_server_verifier(subject)
    try:
        verifier.verify(leaf, [])
    except VerificationError:
        return False
    return True


@pytest.mark.spec("CTR-010.a")
def test_a_leaked_ca_key_signs_only_local_names(tmp_path: Path) -> None:
    clock = Clock()
    files = ensure_tls(tmp_path / "tls", ["autodo.example.com"], clock).files
    ca = load_cert(files.ca_cert)
    constraints = ca.extensions.get_extension_for_class(x509.NameConstraints)
    assert constraints.critical

    for outside in ("bank.example.org", "203.0.113.7", "nas.example.com"):
        assert not _verifies(ca, _sign(files, outside, clock.now), outside, clock.now), outside

    server = load_cert(files.server_cert)
    for own in ("localhost", "autodo.example.com", "127.0.0.1", "::1"):
        assert _verifies(ca, server, own, clock.now), own
    for local in ("laptop.local", "nas.lan", "box.home.arpa", "x.internal", "pc.tail1.ts.net"):
        assert _verifies(ca, _sign(files, local, clock.now), local, clock.now), local
    for address in ("192.168.1.20", "10.0.0.5", "172.16.4.4", "fd12::1", "fe80::1"):
        assert _verifies(ca, _sign(files, address, clock.now), address, clock.now), address


@pytest.mark.spec("CTR-010.b")
def test_a_name_outside_the_ca_makes_a_new_ca(tmp_path: Path) -> None:
    clock = Clock()
    directory = tmp_path / "tls"
    first = ensure_tls(directory, [], clock)
    assert first.ca_created and not first.ca_replaced

    local = ensure_tls(directory, ["laptop.local"], clock)
    assert not local.ca_created and not local.ca_replaced
    assert local.fingerprint == first.fingerprint

    outside = ensure_tls(directory, ["autodo.example.com"], clock)
    assert outside.ca_created and outside.ca_replaced and outside.server_issued
    assert outside.fingerprint != first.fingerprint
    ca, server = load_cert(outside.files.ca_cert), load_cert(outside.files.server_cert)
    assert _signed_by(server, ca)
    assert _verifies(ca, server, "autodo.example.com", clock.now)

    again = ensure_tls(directory, ["autodo.example.com"], clock)
    assert not again.ca_created and not again.server_issued
