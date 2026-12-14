"""Local OCR with OCRmyPDF and Tesseract (``nld``, ``eng``), in the container (ADR 0015).

OCRmyPDF is the image's Debian package, run as a command with its own Python, so its
dependencies stay out of the app's environment. It runs in a temporary folder, with no network
and only ``PATH`` in its environment, at most 20 pages and 120 seconds. Pages that already have
text are left alone (``--skip-text``). A photo becomes a one-page PDF first. Anything that goes
wrong means no text: the document is filed without it (ARC-010.c).
"""

from __future__ import annotations

import io
import logging
import os
import subprocess
import tempfile
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from autodo.ports.ocr import MAX_PAGES, PDF, TIMEOUT_S, OcrResult

log = logging.getLogger(__name__)
COMMAND = "ocrmypdf"
LANGUAGES = "nld+eng"
IMAGE_DPI = "300"


def _pages(data: bytes) -> int | None:
    try:
        reader = PdfReader(io.BytesIO(data))
        return None if reader.is_encrypted else len(reader.pages)
    except (PyPdfError, ValueError, KeyError, TypeError, OSError):
        return None


class OcrMyPdf:
    def __init__(self, timeout_s: int = TIMEOUT_S, max_pages: int = MAX_PAGES) -> None:
        self.timeout_s = timeout_s
        self.max_pages = max_pages

    def ocr(self, data: bytes, mime: str) -> OcrResult | None:
        if mime == PDF:
            pages = _pages(data)
            if pages is None or pages > self.max_pages:
                return None
        with tempfile.TemporaryDirectory(prefix="autodo-ocr-") as folder:
            work = Path(folder)
            source = work / ("in.pdf" if mime == PDF else "in.img")
            out, text = work / "out.pdf", work / "out.txt"
            source.write_bytes(data)
            command = [
                COMMAND,
                "--quiet",
                "--skip-text",
                "--output-type",
                "pdf",
                "-l",
                LANGUAGES,
                "--sidecar",
                str(text),
            ]
            if mime != PDF:
                command += ["--image-dpi", IMAGE_DPI]
            command += [str(source), str(out)]
            env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": folder}
            try:
                done = subprocess.run(
                    command,
                    cwd=folder,
                    env=env,
                    capture_output=True,
                    timeout=self.timeout_s,
                    check=False,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                log.info("OCR did not finish: %s", type(exc).__name__)
                return None
            if done.returncode != 0 or not out.is_file():
                log.info("OCR failed with exit code %s", done.returncode)
                return None
            found = text.read_text(encoding="utf-8", errors="replace") if text.is_file() else ""
            found = "\n".join(line.strip() for line in found.splitlines() if line.strip())
            if not found or found.startswith("[OCR skipped on page"):
                return None
            return OcrResult(out.read_bytes(), found)
