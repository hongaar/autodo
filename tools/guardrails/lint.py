"""Content and file-type lint that keeps real data out of the repo (specs GRD-001 to GRD-004), and
citations of requirement IDs that no spec has (spec_ids)."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from autodo.core.llm.identifiers import IBAN_LENGTHS, bsn_is_valid, iban_is_valid
from tools.guardrails.spec_ids import KnownIds, applies_to, load_known, unknown_citations

SYNTHETIC_DIR = "tests/fixtures/synthetic/"

FICTIONAL_BANK_CODE = "FAKE"
MAX_FILE_BYTES = 500 * 1024

# Public example IBANs used in bank and standards documentation.
ALLOWED_IBANS = frozenset({"NL91ABNA0417164300", "NL02ABNA0123456789", "NL18RABO0123459876"})
# Well-known test BSNs that pass the 11-proef.
ALLOWED_BSNS = frozenset({"111222333", "123456782"})
BSN_KEYWORDS = ("bsn", "burgerservicenummer", "sofinummer")
BSN_WINDOW = 40

RESERVED_EMAIL_DOMAINS = frozenset({"example.com", "example.net", "example.org"})
RESERVED_EMAIL_TLDS = (".example", ".test", ".invalid", ".localhost")
ALLOWED_EMAILS = frozenset({"noreply@anthropic.com"})
ALLOWED_EMAIL_DOMAINS = frozenset({"users.noreply.github.com"})

BLOCKED_EXTENSIONS = frozenset(
    {
        ".sqlite",
        ".sqlite3",
        ".db",
        ".eml",
        ".mbox",
        ".ofx",
        ".qif",
        ".mt940",
        ".sta",
        ".940",
        ".camt",
        ".xls",
        ".xlsx",
        ".pdf",
        ".csv",
        ".xml",
        ".zip",
        ".pem",
        ".key",
        ".p12",
        ".pfx",
        ".gpg",
        ".age",
    }
)
# The Android app's manifest and resources are XML of the app itself, not data (GRD-004.d).
ANDROID_XML = ("android/app/src/main/AndroidManifest.xml", "android/app/src/main/res/")
# Generated or third-party files whose content we don't own (size and type rules still apply).
# Licence texts carry their authors' addresses.
CONTENT_EXCLUDES = (
    "package-lock.json",
    "uv.lock",
    "node_modules/",
    ".agents/skills/",
    "THIRD_PARTY_NOTICES",
    "tools/notices/texts/",
    "frontend/public/third-party-licences.txt",
)

_IBAN_CANDIDATE = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]){11,30}")
_NINE_DIGITS = re.compile(r"(?<!\d)\d{9}(?!\d)")
# The TLD must be alphabetic (skips "pkg@1.2.3"), and a match may not start right after a
# backslash (skips escapes such as "\n@pytest.mark.spec" inside string literals).
_EMAIL = re.compile(
    r"(?<![\w.%+\\-])[A-Za-z0-9._%+-]+@(?P<domain>(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,})(?![\w-])"
)


@dataclass(frozen=True)
class Violation:
    path: str
    line: int
    rule: str
    message: str

    def __str__(self) -> str:
        where = f"{self.path}:{self.line}" if self.line else self.path
        return f"{where}: {self.rule}: {self.message}"


def _mask(value: str) -> str:
    return value[:4] + "…" if len(value) > 4 else "…"


def _iban_candidates(line: str) -> list[str]:
    found: list[str] = []
    for match in _IBAN_CANDIDATE.finditer(line):
        compact = match.group(0).replace(" ", "")
        expected = IBAN_LENGTHS.get(compact[:2])
        candidates = [compact[:expected]] if expected else [compact]
        found.extend(c for c in candidates if iban_is_valid(c))
    return found


def _email_allowed(address: str, domain: str) -> bool:
    address, domain = address.lower(), domain.lower()
    return (
        address in ALLOWED_EMAILS
        or domain in RESERVED_EMAIL_DOMAINS
        or domain in ALLOWED_EMAIL_DOMAINS
        or domain.endswith(RESERVED_EMAIL_TLDS)
    )


def check_text(rel: str, text: str) -> list[Violation]:
    """Apply the IBAN, BSN and email rules to one file's text."""
    violations: list[Violation] = []
    synthetic = rel.startswith(SYNTHETIC_DIR)
    for lineno, line in enumerate(text.splitlines(), start=1):
        for iban in _iban_candidates(line):
            if iban in ALLOWED_IBANS:
                continue
            if synthetic and iban[4:8] == FICTIONAL_BANK_CODE:
                continue
            hint = (
                f"fixtures must use bank code {FICTIONAL_BANK_CODE}"
                if synthetic
                else "real-looking IBAN"
            )
            violations.append(Violation(rel, lineno, "iban", f"{_mask(iban)} ({hint})"))

        lowered = line.lower()
        for match in _NINE_DIGITS.finditer(line):
            number = match.group(0)
            if number in ALLOWED_BSNS or not bsn_is_valid(number):
                continue
            window = lowered[max(0, match.start() - BSN_WINDOW) : match.end() + BSN_WINDOW]
            if any(keyword in window for keyword in BSN_KEYWORDS):
                violations.append(
                    Violation(rel, lineno, "bsn", f"{_mask(number)} near BSN keyword")
                )

        for match in _EMAIL.finditer(line):
            if not _email_allowed(match.group(0), match["domain"]):
                violations.append(
                    Violation(rel, lineno, "email", f"address at {match['domain']} not allowed")
                )
    return violations


def check_file(root: Path, rel: str, known: KnownIds | None = None) -> list[Violation]:
    """Apply all rules (type, size, content, cited IDs) to one repository file."""
    path = root / rel
    if not path.is_file():
        return []
    violations: list[Violation] = []
    suffix = PurePosixPath(rel).suffix.lower()
    android_xml = suffix == ".xml" and rel.startswith(ANDROID_XML)
    if suffix in BLOCKED_EXTENSIONS and not rel.startswith(SYNTHETIC_DIR) and not android_xml:
        violations.append(
            Violation(rel, 0, "data-file", f"{suffix} files may only live in {SYNTHETIC_DIR}")
        )
    size = path.stat().st_size
    if size > MAX_FILE_BYTES:
        violations.append(
            Violation(rel, 0, "file-size", f"{size} bytes exceeds {MAX_FILE_BYTES} bytes")
        )
    if any(rel.startswith(prefix) or rel == prefix for prefix in CONTENT_EXCLUDES):
        return violations
    data = path.read_bytes()
    if b"\0" in data[:8192]:
        return violations
    text = data.decode("utf-8", errors="replace")
    violations.extend(check_text(rel, text))
    if known is not None and applies_to(rel):
        violations.extend(
            Violation(rel, lineno, "spec-id", f"{cited} is in no spec and no active change")
            for lineno, cited in unknown_citations(text, known)
        )
    return violations


def tracked_files(root: Path) -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=root,
        capture_output=True,
        check=True,
    )
    return sorted({p for p in result.stdout.decode().split("\0") if p})


def check_paths(root: Path, paths: list[str] | None = None) -> list[Violation]:
    files = paths if paths else tracked_files(root)
    known = load_known(root)
    violations: list[Violation] = []
    for rel in files:
        violations.extend(check_file(root, Path(rel).as_posix(), known))
    return violations
