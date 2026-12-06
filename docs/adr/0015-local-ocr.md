# ADR 0015: Local OCR with OCRmyPDF and Tesseract

- Status: accepted (owner approval 2026-12-06, change `document-archive`)
- Date: 2026-12-06

## Context
Scanned letters and phone photos are filed without text, so `document.extract_fields` has nothing to read
(ARC-003). The constitution puts OCR inside the container (P1, P14). Any stack change needs an ADR (P12).
`docs/integrations.md` named OCRmyPDF with Tesseract as the candidate, to be compared with a local-model OCR
path on Ollama.

## Options
| | OCRmyPDF + Tesseract (`nld`, `eng`) | Vision model on a host runtime (Ollama, LM Studio) |
|---|---|---|
| Where it runs | In the container, always | On the host, only when the user has a runtime and a vision model |
| Self-contained (P14) | Yes | No: the archive would depend on an optional host service |
| Output | A searchable PDF (text layer, deskewed and rotated), plus plain text | Plain text only |
| Determinism and tests | Deterministic. A slow test runs it on a synthetic Dutch letter rendered at test time | Model-dependent, so it needs an eval set and a pinned model |
| Cost | A bigger image: OCRmyPDF with Debian's Python, Tesseract, two language packs and Ghostscript | No image growth, but RAM and GPU on the host |
| Quality on clean Dutch scans | Good | Good to better on photos and handwriting |

## Decision
Use **OCRmyPDF** with **Tesseract**, from the Debian packages `ocrmypdf`, `tesseract-ocr-nld` and
`tesseract-ocr-eng` in the `dev` and `runtime` images (`ocrmypdf` brings Tesseract and Ghostscript). It sits
behind an `OcrEngine` port, with the adapter `adapters/ocr/ocrmypdf.py`, which runs the `ocrmypdf` command as a
subprocess with no network, at most 20 pages, a 120-second timeout, and `--skip-text` so pages that already have
text are left alone. JPEG and PNG go through OCRmyPDF's image input. The OCRed PDF is a derived object; the
original object is never changed (P4).

OCRmyPDF is not a Python dependency of the app. As a Debian package it runs with Debian's own Python, so its
dependencies (Pillow, pikepdf, pypdfium2 and more) stay out of the app's environment and out of `uv.lock`. Their
licences ship under `/usr/share/doc` in the image, like the rest of the base image's packages, so
`THIRD_PARTY_NOTICES` stays within the 500 KB file limit (GRD). Its version follows Debian's stable release,
like Tesseract's. Pillow and img2pdf are dev dependencies, only to render synthetic letters in tests.

A vision-model path stays possible later as a second `OcrEngine` adapter, chosen per connection like any local
model (ADR 0008). It is not built now.

## Consequences
- The image grows (Debian's Python with OCRmyPDF's libraries, Tesseract, Ghostscript). The smoke test checks
  that `ocrmypdf --version` runs and that Tesseract lists `nld` and `eng`.
- HEIC photos need extra codecs and are left for later.
- ADR 0004 gets an amendment row: OCR is OCRmyPDF and Tesseract.
