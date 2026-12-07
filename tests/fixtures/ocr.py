"""A fake OCR engine: it reads what a test says a scan holds (ARC-010).

Unknown files have no text, so the slow real engine never runs in ordinary tests.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from autodo.ports.ocr import OcrResult
from tests.fixtures.synthetic.pdf import pdf


@dataclass
class FakeOcr:
    scans: dict[bytes, str] = field(default_factory=dict[bytes, str])
    """File bytes → the text OCR finds in them."""
    fail: bool = False
    calls: list[str] = field(default_factory=list[str])

    def ocr(self, data: bytes, mime: str) -> OcrResult | None:
        self.calls.append(mime)
        text = self.scans.get(data)
        if self.fail or text is None:
            return None
        return OcrResult(pdf(*text.splitlines()), text)


def scan(*lines: str) -> bytes:
    """An image-only stand-in: a PDF with an empty page and the lines as a comment, so each
    scan has its own bytes but no text layer."""
    marker = ("% scan: " + " | ".join(lines)).encode("latin-1")
    return pdf().replace(b"%PDF-1.4\n", b"%PDF-1.4\n" + marker + b"\n", 1)
