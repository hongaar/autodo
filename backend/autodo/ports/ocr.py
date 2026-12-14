"""Reading scanned files: an OCR engine (documents/archive, ARC-010, ADR 0015)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

PDF = "application/pdf"
JPEG = "image/jpeg"
PNG = "image/png"
OCR_TYPES = (PDF, JPEG, PNG)
SUFFIXES = {".pdf": PDF, ".jpg": JPEG, ".jpeg": JPEG, ".png": PNG}
MAX_PAGES = 20
TIMEOUT_S = 120


def ocr_type(mime: str, filename: str) -> str | None:
    """The file's type when OCR can read it, from its MIME type or else its name."""
    if mime in OCR_TYPES:
        return mime
    dot = filename.rfind(".")
    return SUFFIXES.get(filename[dot:].lower()) if dot >= 0 else None


@dataclass(frozen=True, slots=True)
class OcrResult:
    pdf: bytes
    """A PDF with a text layer: the scan with OCR, or the photo turned into a page."""
    text: str


class OcrEngine(Protocol):
    def ocr(self, data: bytes, mime: str) -> OcrResult | None:
        """Read a PDF, JPEG or PNG locally; ``None`` when it fails or finds no text."""
        ...
