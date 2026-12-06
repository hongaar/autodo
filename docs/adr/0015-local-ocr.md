# ADR 0015: Local OCR with OCRmyPDF and Tesseract

- Status: proposed (change `document-archive`)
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
| Cost | About 60 MB more image (Tesseract, two language packs, Ghostscript) | No image growth, but RAM and GPU on the host |
| Quality on clean Dutch scans | Good | Good to better on photos and handwriting |

## Decision
Use **OCRmyPDF** (a locked Python dependency) with the Debian packages `tesseract-ocr`, `tesseract-ocr-nld`,
`tesseract-ocr-eng` and `ghostscript` in the `dev` and `runtime` images. It sits behind an `OcrEngine` port, with
the adapter `adapters/ocr/ocrmypdf.py`. It runs as a subprocess with no network, at most 20 pages, a 120-second
timeout, and `--skip-text` so pages that already have text are left alone. JPEG and PNG go through OCRmyPDF's
image input. The OCRed PDF is a derived object; the original object is never changed (P4).

A vision-model path stays possible later as a second `OcrEngine` adapter, chosen per connection like any local
model (ADR 0008). It is not built now.

## Consequences
- The image grows by about 60 MB. The smoke test checks that `ocrmypdf --version` and the two language packs
  are present.
- HEIC photos need extra codecs and are left for later.
- ADR 0004 gets an amendment row: OCR is OCRmyPDF and Tesseract.
