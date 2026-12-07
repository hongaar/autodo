"""The OCR engine port: the real OCRmyPDF adapter and the fake behave alike (ARC-010, ADR 0015).

The real engine needs Tesseract with ``nld`` and ``eng`` (the dev image has them); those tests
are ``slow``. The letter is synthetic and rendered at runtime, never committed as a file.
"""

from __future__ import annotations

import io
import shutil

import img2pdf  # pyright: ignore[reportMissingTypeStubs]
import pytest
from PIL import Image, ImageDraw, ImageFont

from autodo.adapters.ocr.ocrmypdf import OcrMyPdf
from autodo.ports.ocr import JPEG, PDF, PNG, OcrEngine, ocr_type
from tests.fixtures.ocr import FakeOcr, scan
from tests.fixtures.synthetic.pdf import pdf

LINES = ("Gemeente Voorbeeld", "Aanslag afvalstoffenheffing", "Bedrag 312 euro")


def letter_png() -> bytes:
    page = Image.new("L", (1700, 700), 255)
    draw = ImageDraw.Draw(page)
    font = ImageFont.load_default(size=64)
    for n, line in enumerate(LINES):
        draw.text((100, 100 + n * 160), line, fill=0, font=font)
    out = io.BytesIO()
    page.save(out, format="PNG", dpi=(300, 300))
    return out.getvalue()


def letter_pdf() -> bytes:
    made = img2pdf.convert(letter_png())  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
    assert isinstance(made, bytes)
    return made


def real() -> OcrEngine:
    if shutil.which("ocrmypdf") is None or shutil.which("tesseract") is None:
        pytest.fail("OCRmyPDF and Tesseract are required for this test; the dev image has them")
    return OcrMyPdf()


def test_types_ocr_can_read() -> None:
    assert ocr_type("application/octet-stream", "scan.PDF") == PDF
    assert ocr_type("image/jpeg", "photo") == JPEG
    assert ocr_type("application/octet-stream", "receipt.png") == PNG
    assert ocr_type("text/plain", "notes.txt") is None


def test_the_fake_reads_only_what_it_is_told() -> None:
    engine: OcrEngine = FakeOcr({scan("A"): "A"})
    found = engine.ocr(scan("A"), PDF)
    assert found is not None and found.text == "A" and found.pdf.startswith(b"%PDF")
    assert engine.ocr(scan("B"), PDF) is None


@pytest.mark.slow
def test_a_scanned_letter_is_read() -> None:
    found = real().ocr(letter_pdf(), PDF)
    assert found is not None
    assert "Voorbeeld" in found.text and "afvalstoffenheffing" in found.text
    assert found.pdf.startswith(b"%PDF")


@pytest.mark.slow
def test_a_photo_is_read() -> None:
    found = real().ocr(letter_png(), PNG)
    assert found is not None and "Voorbeeld" in found.text


@pytest.mark.slow
def test_a_pdf_with_text_or_junk_gives_nothing() -> None:
    engine = real()
    assert engine.ocr(pdf("Already text"), PDF) is None
    assert engine.ocr(b"not a file", PNG) is None
    assert engine.ocr(b"%PDF-1.4 broken", PDF) is None
