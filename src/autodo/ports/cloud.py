"""Cloud storage drivers (spec STO-005, STO-006, STO-013 to STO-015).

A driver signs the user in to their own cloud storage and then opens autodo's folder there as a
:class:`~autodo.ports.storage.StorageBackend`. Core sync logic sees only these two ports, never a
provider (P6).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol

from autodo.ports.storage import StorageBackend, StorageError


class SignInFailed(StorageError):
    """The provider refused, the code expired, or the user cancelled. User-facing (STO-006.d)."""


class SignInExpired(StorageError):
    """Stored credentials no longer work; the user must sign in again (HLT-008.b)."""


@dataclass(frozen=True)
class SignInPrompt:
    """What the page shows: a URL to open in any browser, and a code to enter there, if any."""

    url: str
    code: str | None = None


@dataclass(frozen=True)
class SignedIn:
    credentials: bytes = field(repr=False)
    """Opaque to core; sealed in the vault (STO-004, STO-014, STO-015)."""
    account: str
    """What to show for the account, such as an email address."""


class SignIn(Protocol):
    prompt: SignInPrompt

    def poll(self) -> SignedIn | None:
        """``None`` while waiting; the credentials once the user approved; raises
        :class:`SignInFailed` when it can't succeed any more."""
        ...

    def cancel(self) -> None: ...


CredentialsSaver = Callable[[bytes], None]
"""Called with refreshed credentials, so the vault always holds the newest (STO-014.a)."""


class CloudDriver(Protocol):
    name: str
    """``proton_drive`` or ``google_drive``."""
    label: str
    """Shown in the UI, such as ``Google Drive``."""
    hosts: tuple[str, ...]
    """Every host the driver talks to; anything else is refused (STO-013)."""

    def start_sign_in(self) -> SignIn: ...

    def open(self, credentials: bytes, vault_id: str, save: CredentialsSaver) -> StorageBackend:
        """autodo's folder for ``vault_id``, created when missing (STO-006)."""
        ...

    def vaults(self, credentials: bytes, save: CredentialsSaver) -> list[str]:
        """The ids of the vault folders this account holds that autodo can see; creates nothing
        (SHR-001, SHR-011)."""
        ...

    def folder(self, vault_id: str) -> str:
        """The folder's name as the user sees it in their cloud storage."""
        ...


def keeps_papers(driver: CloudDriver) -> bool:
    """Whether a driver's folders have the ``papers`` ability (STO-017), known without opening
    one, so choosing a place never waits for a running sync."""
    return bool(getattr(driver, "papers", False))


def inbox_folder(driver: CloudDriver, papers: str) -> str | None:
    """Where a driver with the ``inbox`` ability keeps the inbox folder inside the papers folder
    named ``papers``, as the user sees it in their cloud storage; ``None`` for a driver without
    it (STO-016)."""
    method = getattr(driver, "inbox_folder", None)
    return str(method(papers)) if callable(method) else None
