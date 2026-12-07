"""The socket implementation of the host-service probe (CON-013, CON-014).

It opens one TCP connection to an address it is given, reads the first answer and closes. For
IMAP that is the server's greeting; for HTTP it sends ``GET /`` and reads the status line. It
never logs in and sends no credential.
"""

from __future__ import annotations

import socket

from autodo.ports.hostservices import ServiceProtocol


class SocketHostProbe:
    def resolve(self, name: str) -> list[str]:
        try:
            infos = socket.getaddrinfo(name, None, type=socket.SOCK_STREAM)
        except (OSError, UnicodeError):
            return []
        return list(dict.fromkeys(str(info[4][0]) for info in infos))

    def answers(self, address: str, port: int, protocol: ServiceProtocol, timeout: float) -> bool:
        try:
            with socket.create_connection((address, port), timeout=max(timeout, 0.05)) as sock:
                if protocol == "http":
                    sock.sendall(b"GET / HTTP/1.0\r\nHost: " + address.encode() + b"\r\n\r\n")
                    return _first_line(sock).startswith(b"HTTP/")
                return _first_line(sock).startswith(b"* OK")
        except OSError:
            return False


def _first_line(sock: socket.socket) -> bytes:
    data = b""
    while b"\n" not in data and len(data) < 512:
        chunk = sock.recv(512)
        if not chunk:
            break
        data += chunk
    return data
