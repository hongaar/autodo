"""TLS material and settings for mail tests: certificates made per test, never real ones."""

from __future__ import annotations

import ssl
from dataclasses import dataclass
from pathlib import Path

import trustme

from autodo.adapters.mail.imap import fingerprint
from autodo.ports.mail import Security, ServerSettings
from tests.fixtures.imap_server import ImapTestServer

PASS = "mail-test-pass-0123"  # noqa: S105 - synthetic
USER = "alex@example.com"


@dataclass
class Tls:
    ca: trustme.CA
    context: ssl.SSLContext
    der: bytes

    @property
    def fingerprint(self) -> str:
        return fingerprint(self.der)

    def cafile(self, folder: Path) -> str:
        path = folder / "ca.pem"
        self.ca.cert_pem.write_to_path(str(path))
        return str(path)


def tls(*names: str, ca: trustme.CA | None = None) -> Tls:
    """A server certificate for ``names`` (default ``127.0.0.1``), issued by a throwaway CA."""
    ca = ca or trustme.CA()
    cert = ca.issue_cert(*(names or ("127.0.0.1",)))
    context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    cert.configure_cert(context)
    der = ssl.PEM_cert_to_DER_cert(cert.cert_chain_pems[0].bytes().decode())
    return Tls(ca, context, der)


def settings(
    server: ImapTestServer,
    *,
    pinned: str | None = None,
    security: Security = Security.STARTTLS,
    host: str = "127.0.0.1",
    password: str = PASS,
) -> ServerSettings:
    return ServerSettings(host, server.port, security, USER, password, pinned)
