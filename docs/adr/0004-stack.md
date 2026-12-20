# ADR 0004: Tech stack

- Status: accepted (the "Web" row is amended by ADR 0018; spaCy joins the stack through ADR 0020; Kotlin and the Android toolchain join it for `android/` through ADR 0022)
- Date: 2026-11-30

| Concern | Pick | Why |
|---|---|---|
| Language | Python 3.13 + uv | Best ecosystem for CSV/XML/PDF parsing, IMAP and PDF generation. One language for the app, jobs and tooling. |
| DB | SQLite (WAL) via SQLAlchemy 2 Core + Alembic | Single user, single file, trivial consistent backups. Postgres would be ops overhead with no gain. DuckDB is a possible later addition as a read-only analytics engine. |
| Web | FastAPI with a JSON API; the app in `frontend/`: React, TypeScript and Vite, built to static files the instance serves (ADR 0018) | One origin, no Node at runtime, no CDN (P1, P14); tested with Playwright against the real backend. |
| Parsing | lxml (CAMT.053, XSD-validated), an MT940 library (picked in the adapter spec), pdfplumber, imap-tools | Mature, boring. |
| Invoice PDF | WeasyPrint from HTML templates | Deterministic output, testable through text extraction. |
| Scheduler | ~~systemd user timers in WSL2~~ → in-process scheduler inside the container, catching up missed runs on start (ADR 0005) | No host dependency, and it works the same under every runtime. Staleness warnings cover the gaps. |
| LAN access | Localhost by default, LAN opt-in per instance in the UI. The app makes its own local CA (`cryptography`) instead of mkcert, plus argon2id login (ADR 0005, 0006) | Other devices in the household can connect with no internet exposure and no host tools. |
| Secrets | ~~`pass` (GPG)~~ → app vault inside the encrypted database (ADR 0006) | No host keyring. Unlocked by login. |
| Local LLM | ~~Ollama on the Windows host (Vulkan/CPU on an integrated GPU), small models, chosen by eval, pinned by digest~~ → any OpenAI-compatible runtime on the host (Ollama, LM Studio), reached through the host gateway, as a connection tied to that machine (ADR 0020) | ADR 0020. A local model is optional: the user picks one model, here or online. |
| Name finder | spaCy with `nl_core_news_md` and `en_core_web_md`, CPU only, baked into the image (ADR 0020) | Hides names, addresses, email addresses and amounts before text goes online, without a local LLM (P5). |
| Encryption at rest | ~~BitLocker / Device Encryption, SQLCipher deferred~~ → app vault: SQLCipher database plus AES-256-GCM objects (ADR 0006). Host disk encryption stays recommended | The data travels to a second laptop through a sync folder, so the host's disk encryption can't be relied on. |
| Packaging | One OCI image, one container, runtime-agnostic (`wslc`, docker, podman, nerdctl); dev container from the same base (ADR 0005) | Self-contained: one artefact to install, restore or share. |
| Quality | pytest, hypothesis, Playwright, ruff, pyright (strict on core/ports), import-linter, pre-commit, betterleaks, GitHub Actions | |
| Spec tooling | OpenSpec (npm, pinned) + `tools/spec_trace` | ADR 0001. |
| Android app | Kotlin, Gradle (wrapper, pinned), the Android SDK, AndroidX WebKit, ZXing, JUnit, in `android/` (ADR 0022) | A small native shell around the instance's own frontend; built and tested in CI. |

## Amendment (2026-11-30, change `constitution-self-contained`)
The rows for scheduler, LAN access, secrets and encryption at rest are superseded, and a packaging row has been
added. The details are in ADR 0005 (container runtime), ADR 0006 (vault) and ADR 0007 (shared data location).
Struck-through values describe the code until the Phase 1.5 changes land.

## Amendment (2026-12-02, change `constitution-assistant-platform`)
- **Removed:** `pass`, systemd user timers and mkcert. Their replacements (vault, in-process scheduler, the app's
  own CA) were already decided, and step 1 (`platform-reset`) deletes the old code.
- **LLM clients:** the official `openai` SDK (OpenAI and every OpenAI-compatible endpoint) and the official
  `anthropic` SDK, behind our own LLM port. No router framework (ADR 0020).
- **Storage drivers:** one library per `StorageBackend` driver, chosen in that driver's change. Examples are the
  Google API client for Drive and an S3 client for S3-compatible storage.
- **Chat streaming:** server-sent events through HTMX's SSE extension. Still no SPA build chain.
- **Local LLM:** see the amended row above.

## Amendment (2026-12-06, change `document-archive`)
- **OCR:** OCRmyPDF with Tesseract (`nld`, `eng`), from the image's Debian packages, run as a command behind the
  `OcrEngine` port (ADR 0015). It is not a Python dependency of the app.


## Amendment (2026-12-07, change `storage-drivers-sync`)
- **Cloud storage:** Google's official Python client (`google-api-python-client`, `google-auth`,
  `google-auth-httplib2`) for the `google_drive` driver, and the official Proton Drive CLI, a standalone binary
  pinned in the image, for `proton_drive` (ADR 0017).
- **restic is removed** from the image and the dev container, with the backup target (ADR 0003 is superseded).
