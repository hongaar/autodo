"""PDF text with ``pypdf`` (documents/archive design 1).

An encrypted, broken or image-only PDF has no text here; it is filed without it (ARC-003).
"""

from __future__ import annotations

import io
import logging

from pypdf import PdfReader
from pypdf.errors import PyPdfError

log = logging.getLogger(__name__)
PDF = "application/pdf"
MAX_PAGES = 20


class PdfText:
    def text(self, data: bytes, mime: str) -> str | None:
        if mime != PDF and not data.startswith(b"%PDF"):
            return None
        try:
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted:
                return None
            pages = [p.extract_text() or "" for p in reader.pages[:MAX_PAGES]]
        except (PyPdfError, ValueError, KeyError, TypeError, OSError) as exc:
            log.info("a PDF could not be read: %s", type(exc).__name__)
            return None
        text = "\n".join(p.strip() for p in pages if p.strip())
        return text or None
