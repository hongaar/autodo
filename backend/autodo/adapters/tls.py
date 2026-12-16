"""The instance's own certificate authority and server certificate (spec CTR-004, CTR-010).

The CA is kept, because people install it on their devices, while its name constraint permits
every wanted name. It signs only local names, so a leaked key cannot vouch for other sites. The
server certificate is reissued when it nears expiry or its names change. Keys are written
owner-only, through a temporary file and a rename.
"""

from __future__ import annotations

import ipaddress
import os
import secrets
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from autodo.core.clients import ALLOWED_NETWORKS

DEFAULT_NAMES = ("localhost", "127.0.0.1", "::1")
LOCAL_DOMAINS = ("localhost", "local", "lan", "home.arpa", "internal", "ts.net")
"""Names the CA may sign for, each with every name under it (CTR-010)."""
CA_VALIDITY = timedelta(days=3650)
SERVER_VALIDITY = timedelta(days=397)
RENEW_BEFORE = timedelta(days=30)
BACKDATE = timedelta(minutes=5)
KEY_MODE = 0o600
DIR_MODE = 0o700

IPAddress = ipaddress.IPv4Address | ipaddress.IPv6Address


@dataclass(frozen=True)
class TlsFiles:
    directory: Path

    @property
    def ca_cert(self) -> Path:
        return self.directory / "ca.pem"

    @property
    def ca_key(self) -> Path:
        return self.directory / "ca-key.pem"

    @property
    def server_cert(self) -> Path:
        return self.directory / "server.pem"

    @property
    def server_key(self) -> Path:
        return self.directory / "server-key.pem"


@dataclass(frozen=True)
class TlsState:
    files: TlsFiles
    fingerprint: str
    """SHA-256 of the CA certificate, as colon-separated upper-case hex."""
    ca_created: bool
    ca_replaced: bool
    """A CA existed but did not permit a wanted name, so devices must trust the new one."""
    server_issued: bool


def fingerprint(cert: x509.Certificate) -> str:
    return ":".join(f"{b:02X}" for b in cert.fingerprint(hashes.SHA256()))


def ca_der(files: TlsFiles) -> bytes:
    return load_cert(files.ca_cert).public_bytes(serialization.Encoding.DER)


def load_cert(path: Path) -> x509.Certificate:
    return x509.load_pem_x509_certificate(path.read_bytes())


def _write(path: Path, data: bytes, mode: int) -> None:
    tmp = path.with_name(f".{path.name}.{secrets.token_hex(4)}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    try:
        os.write(fd, data)
        os.fsync(fd)
    finally:
        os.close(fd)
    tmp.chmod(mode)
    tmp.replace(path)


def _key_pem(key: ec.EllipticCurvePrivateKey) -> bytes:
    return key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )


def _general_names(names: Iterable[str]) -> list[x509.GeneralName]:
    result: list[x509.GeneralName] = []
    for name in names:
        try:
            result.append(x509.IPAddress(ipaddress.ip_address(name)))
        except ValueError:
            result.append(x509.DNSName(name))
    return result


def wanted_names(hostnames: Iterable[str]) -> tuple[str, ...]:
    """The defaults plus the configured names, without duplicates, in a stable order."""
    seen: dict[str, None] = dict.fromkeys(DEFAULT_NAMES)
    for name in hostnames:
        seen.setdefault(name.strip().lower(), None)
    return tuple(seen)


def certificate_names(cert: x509.Certificate) -> frozenset[str]:
    try:
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    except x509.ExtensionNotFound:
        return frozenset()
    dns = {str(n).lower() for n in san.get_values_for_type(x509.DNSName)}
    ips: list[IPAddress] = san.get_values_for_type(x509.IPAddress)  # pyright: ignore[reportAssignmentType]
    return frozenset(dns | {str(ip) for ip in ips})


def _normalised(names: Iterable[str]) -> frozenset[str]:
    result: set[str] = set()
    for name in names:
        try:
            result.add(str(ipaddress.ip_address(name)))
        except ValueError:
            result.add(name.lower())
    return frozenset(result)


Network = ipaddress.IPv4Network | ipaddress.IPv6Network


def name_constraints(names: Iterable[str]) -> x509.NameConstraints:
    """The local names and WEB-002 ranges, plus the given names outside them (CTR-010)."""
    domains: list[str] = list(LOCAL_DOMAINS)
    networks: list[Network] = list(ALLOWED_NETWORKS)
    for name in _normalised(names):
        if _permitted(name, domains, networks):
            continue
        try:
            networks.append(ipaddress.ip_network(name))
        except ValueError:
            domains.append(name)
    subtrees: list[x509.GeneralName] = [x509.DNSName(d) for d in domains]
    subtrees += [x509.IPAddress(n) for n in networks]
    return x509.NameConstraints(permitted_subtrees=subtrees, excluded_subtrees=None)


def _permitted(name: str, domains: Iterable[str], networks: Iterable[Network]) -> bool:
    try:
        ip = ipaddress.ip_address(name)
    except ValueError:
        return any(name == d or name.endswith(f".{d}") for d in domains)
    return any(ip.version == n.version and ip in n for n in networks)


def ca_permits(ca: x509.Certificate, names: Iterable[str]) -> bool:
    """Whether the CA's name constraint lets it sign for every one of ``names``."""
    try:
        constraints = ca.extensions.get_extension_for_class(x509.NameConstraints).value
    except x509.ExtensionNotFound:
        return True
    subtrees = constraints.permitted_subtrees or []
    domains = [str(n.value).lower() for n in subtrees if isinstance(n, x509.DNSName)]
    networks: list[Network] = [n.value for n in subtrees if isinstance(n, x509.IPAddress)]  # pyright: ignore[reportAssignmentType]
    return all(_permitted(name, domains, networks) for name in _normalised(names))


def _create_ca(files: TlsFiles, names: tuple[str, ...], now: datetime) -> None:
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name(
        [
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "autodo"),
            x509.NameAttribute(NameOID.COMMON_NAME, f"autodo local CA {secrets.token_hex(4)}"),
        ]
    )
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - BACKDATE)
        .not_valid_after(now + CA_VALIDITY)
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(name_constraints(names), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=False,
                content_commitment=False,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=True,
                crl_sign=True,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .sign(key, hashes.SHA256())
    )
    _write(files.ca_key, _key_pem(key), KEY_MODE)
    _write(files.ca_cert, cert.public_bytes(serialization.Encoding.PEM), 0o644)


def _issue_server(files: TlsFiles, names: tuple[str, ...], now: datetime) -> None:
    ca_cert = load_cert(files.ca_cert)
    ca_key = serialization.load_pem_private_key(files.ca_key.read_bytes(), password=None)
    if not isinstance(ca_key, ec.EllipticCurvePrivateKey):
        raise ValueError(f"{files.ca_key} is not an EC private key")
    key = ec.generate_private_key(ec.SECP256R1())
    cert = (
        x509.CertificateBuilder()
        .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, names[0])]))
        .issuer_name(ca_cert.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - BACKDATE)
        .not_valid_after(now + SERVER_VALIDITY)
        .add_extension(x509.SubjectAlternativeName(_general_names(names)), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(
            x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()),
            critical=False,
        )
        .sign(ca_key, hashes.SHA256())
    )
    _write(files.server_key, _key_pem(key), KEY_MODE)
    _write(files.server_cert, cert.public_bytes(serialization.Encoding.PEM), 0o644)


def _server_current(files: TlsFiles, names: tuple[str, ...], now: datetime) -> bool:
    if not (files.server_cert.is_file() and files.server_key.is_file()):
        return False
    try:
        cert = load_cert(files.server_cert)
        ca = load_cert(files.ca_cert)
    except ValueError:
        return False
    return (
        cert.issuer == ca.subject
        and cert.not_valid_after_utc - now > RENEW_BEFORE
        and certificate_names(cert) == _normalised(names)
    )


def ensure_tls(
    directory: Path, hostnames: Iterable[str], clock: Callable[[], datetime]
) -> TlsState:
    """Keep or make the CA, and (re)issue the server certificate when needed (CTR-004, CTR-010)."""
    if not directory.exists():
        directory.mkdir(mode=DIR_MODE, parents=True)
    directory.chmod(DIR_MODE)
    files = TlsFiles(directory)
    now = clock()
    names = wanted_names(hostnames)
    existing = files.ca_cert.is_file() and files.ca_key.is_file()
    ca_replaced = existing and not ca_permits(load_cert(files.ca_cert), names)
    ca_created = not existing or ca_replaced
    if ca_created:
        _create_ca(files, names, now)
    issued = ca_created or not _server_current(files, names, now)
    if issued:
        _issue_server(files, names, now)
    for key in (files.ca_key, files.server_key):
        key.chmod(KEY_MODE)
    return TlsState(files, fingerprint(load_cert(files.ca_cert)), ca_created, ca_replaced, issued)
