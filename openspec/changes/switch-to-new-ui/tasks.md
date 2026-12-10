## 1. Serve the app at the root

- [x] 1.1 Build the frontend with base `/`; drop the `/next/` prefix from routes, API constants (`_setup.py`, `firstrun.py`, `next_app.safe_next`), `security.py` and `UNCLAIMED_PATHS`
- [x] 1.2 Serve the entry page for every screen address, the assets under `/assets/`, and keep `/api/`, `/healthz`, `/tls` and its CA downloads (API-001, WEB-003)
- [x] 1.3 Move the calendar feed `GET /calendar/{name}` out of `followup_pages.py` into its own module (CAL-001)
- [x] 1.4 Add `POST /api/logout` and use it from the user menu (UIX-027.b, USR-005.b)
- [x] 1.5 Remove `AUTODO_NEXT_UI`, `WebContext.next_ui` and everything that read it

## 2. Remove the old UI

- [x] 2.1 Move logic that lives in page handlers (folders, VAT period and lines, valuations, reconciliation dismissals, subject merge) into its core service
- [x] 2.2 Delete the page routers, `admin.py`, the old `auth.py` routes, `wizard.py`, `ui.py`, `texts.py`, `core_texts.py`, `i18n.py`, `formats.py`, `markdown.py`, `templates/`, `styles/` and `static/`
- [x] 2.3 Delete `tools/ui_build`, `tools/ui_preview` and `tools/ui_texts`, the `ui-assets` gate, and Tailwind and daisyUI from `package.json`
- [x] 2.4 Delete `tests/integration/web/` and the old browser tests; move tests of logic to the service or the API

## 3. Tests per scenario

- [x] 3.1 accounting/reconciliation: write or update tests tagged REC-009.a
- [x] 3.2 accounting/reconciliation: delete the tests tagged only REC-007.a, REC-007.b, REC-008.a, REC-008.b
- [x] 3.3 accounting/vat-reporting: write or update tests tagged VAT-008.a, VAT-008.b, VAT-009.a, VAT-010.a, VAT-010.b, VAT-011.a, VAT-012.a, VAT-013.a, VAT-014.a, VAT-015.a, VAT-015.b, VAT-016.a, VAT-019.a
- [x] 3.4 assistant/action-log: write or update tests tagged ACT-003.a, ACT-003.d, ACT-005.b, ACT-005.c, ACT-008.a
- [x] 3.5 assistant/action-log: delete the tests tagged only ACT-004.a, ACT-006.a
- [x] 3.6 assistant/briefing: write or update tests tagged BRF-006.a
- [x] 3.7 assistant/briefing: delete the tests tagged only BRF-001.a, BRF-001.b, BRF-002.a, BRF-002.b, BRF-003.a, BRF-003.b, BRF-004.a, BRF-004.b, BRF-004.c, BRF-005.a, BRF-005.b
- [x] 3.8 assistant/chat: write or update tests tagged CHT-001.a, CHT-001.b, CHT-002.a, CHT-003.a, CHT-003.b, CHT-003.c, CHT-006.a, CHT-006.b, CHT-007.a, CHT-021.a
- [x] 3.9 assistant/chat: delete the tests tagged only CHT-010.a, CHT-010.b, CHT-004.a, CHT-004.b, CHT-004.c, CHT-005.a, CHT-008.a, CHT-008.b, CHT-008.c, CHT-008.d, CHT-009.a, CHT-009.b, CHT-009.c, CHT-011.a, CHT-011.b, CHT-011.c, CHT-011.d, CHT-012.a, CHT-012.b, CHT-012.c, CHT-013.a, CHT-013.b, CHT-014.a, CHT-014.b, CHT-014.c, CHT-014.d
- [x] 3.10 assistant/links: write or update tests tagged LNK-003.a
- [x] 3.11 assistant/links: delete the tests tagged only LNK-004.a
- [x] 3.12 assistant/memory: write or update tests tagged MEM-002.b, MEM-003.a, MEM-005.a, MEM-007.c, MEM-008.b, MEM-011.a, MEM-011.c, MEM-013.a, MEM-013.c, MEM-013.d, MEM-013.e
- [x] 3.13 assistant/scopes: write or update tests tagged SCP-002.a, SCP-002.b, SCP-002.c, SCP-007.a, SCP-013.a, SCP-013.b, SCP-014.a, SCP-014.b, SCP-015.c
- [x] 3.14 assistant/scopes: delete the tests tagged only SCP-008.a, SCP-008.b
- [x] 3.15 assistant/search: write or update tests tagged SRH-006.a, SRH-006.c, SRH-007.b, SRH-008.b, SRH-010.a, SRH-012.d
- [x] 3.16 assistant/search: delete the tests tagged only SRH-005.a, SRH-005.b
- [x] 3.17 assistant/subjects: write or update tests tagged SBJ-001.a, SBJ-002.a, SBJ-003.a, SBJ-006.a
- [x] 3.18 assistant/subjects: delete the tests tagged only SBJ-007.a
- [x] 3.19 assistant/tools-and-autonomy: write or update tests tagged AUT-001.a, AUT-001.b, AUT-010.e, AUT-013.a, AUT-013.b, AUT-013.d
- [x] 3.20 assistant/tuning: write or update tests tagged TUN-001.a, TUN-003.a, TUN-006.a, TUN-008.a, TUN-008.b, TUN-010.a, TUN-016.a, TUN-017.a, TUN-018.a, TUN-019.a
- [x] 3.21 assistant/tuning: delete the tests tagged only TUN-015.a, TUN-007.a, TUN-011.a
- [x] 3.22 documents/archive: write or update tests tagged ARC-004.a, ARC-005.a, ARC-006.a, ARC-006.b, ARC-009.b, ARC-010.a, ARC-011.a, ARC-011.c, ARC-012.a
- [x] 3.23 finance/fx-rates: write or update tests tagged FX-001.a, FX-001.b, FX-003.a, FX-005.a, FX-005.b
- [x] 3.24 finance/net-worth: write or update tests tagged NW-001.a, NW-002.a, NW-002.b, NW-003.a, NW-003.b, NW-004.a, NW-006.a, NW-007.a, NW-008.a, NW-008.b, NW-009.a, NW-009.b, NW-010.a
- [x] 3.25 ingestion/file-inbox: write or update tests tagged INB-002.a, INB-003.c, INB-003.d, INB-005.a, INB-005.c
- [x] 3.26 ingestion/file-inbox: delete the tests tagged only INB-006.a, INB-006.b
- [x] 3.27 ledger/accounts-ledger: write or update tests tagged LED-011.a, LED-014.b, LED-015.a, LED-015.b
- [x] 3.28 ledger/accounts-ledger: delete the tests tagged only LED-013.a, LED-013.b, LED-013.c
- [x] 3.29 llm/gateway: write or update tests tagged LLM-001.a, LLM-002.a, LLM-002.c, LLM-006.b, LLM-007.c, LLM-007.d, LLM-009.a, LLM-009.b, LLM-012.a, LLM-016.a, LLM-016.b, LLM-016.c, LLM-016.d, LLM-017.e, LLM-018.a
- [x] 3.30 llm/redaction: write or update tests tagged RED-003.b, RED-008.b
- [x] 3.31 llm/scoring: write or update tests tagged MSC-002.a, MSC-003.a, MSC-003.b
- [x] 3.32 llm/scoring: delete the tests tagged only MSC-004.a, MSC-004.b
- [x] 3.33 mail/imap-source: write or update tests tagged MIN-002.b, MIN-003.b, MIN-006.a, MIN-006.c, MIN-008.a, MIN-008.b, MIN-008.c, MIN-009.a, MIN-009.d, MIN-010.a, MIN-010.b, MIN-010.c
- [x] 3.34 mail/imap-source: delete the tests tagged only MIN-007.a, MIN-007.b
- [x] 3.35 mail/mailbox-actions: write or update tests tagged MBX-002.a, MBX-004.c
- [x] 3.36 mail/triage: write or update tests tagged MTR-003.a, MTR-010.d, MTR-015.a, MTR-015.b, MTR-016.a, MTR-016.b, MTR-025.a
- [x] 3.37 mail/triage: delete the tests tagged only MTR-017.a, MTR-017.b, MTR-007.a, MTR-007.b, MTR-018.a
- [x] 3.38 platform/connections: write or update tests tagged CON-001.a, CON-001.b, CON-001.c, CON-002.c, CON-003.a, CON-003.b, CON-003.c, CON-004.a, CON-005.a, CON-005.b, CON-005.c, CON-005.d, CON-006.a, CON-006.b, CON-007.a, CON-007.c, CON-008.a, CON-008.b, CON-008.c, CON-009.a, CON-009.b, CON-009.d, CON-010.a, CON-010.b, CON-010.c, CON-011.a, CON-011.b, CON-011.c, CON-011.d, CON-011.e, CON-012.a, CON-012.b, CON-012.c, CON-013.a, CON-015.a, CON-015.b, CON-015.c
- [x] 3.39 platform/container-runtime: write or update tests tagged CTR-002.a, CTR-004.a, CTR-005.a, CTR-008.b, CTR-008.c, CTR-008.f
- [x] 3.40 platform/dev-loop: write or update tests tagged DEV-004.a, DEV-004.b, DEV-005.a
- [x] 3.41 platform/language: write or update tests tagged LNG-001.a, LNG-001.b, LNG-001.c, LNG-002.a, LNG-002.b, LNG-002.c, LNG-002.d, LNG-006.a, LNG-006.b
- [x] 3.42 platform/language: delete the tests tagged only LNG-005.a, LNG-007.a, LNG-007.b, LNG-007.c
- [x] 3.43 platform/releases: write or update tests tagged REL-001.a, REL-007.b, REL-017.a, REL-017.b, REL-017.c, REL-017.d, REL-019.a, REL-019.b, REL-019.c, REL-019.d, REL-021.a, REL-021.b, REL-022.a, REL-022.b
- [x] 3.44 platform/releases: delete the tests tagged only REL-020.a, REL-020.b, REL-020.c, REL-008.a, REL-008.b, REL-008.c, REL-008.d
- [x] 3.45 platform/scheduler-jobs: write or update tests tagged JOB-004.a, JOB-004.b, JOB-004.c, JOB-006.a
- [x] 3.46 platform/scheduler-jobs: delete the tests tagged only JOB-005.a
- [x] 3.47 platform/settings-store: write or update tests tagged SET-011.a, SET-012.a, SET-012.b
- [x] 3.48 platform/settings-store: delete the tests tagged only SET-003.a, SET-003.b, SET-006.a
- [x] 3.49 platform/settings-ui: write or update tests tagged CFG-011.b, CFG-011.c, CFG-020.a, CFG-020.b, CFG-020.d, CFG-020.e, CFG-021.a
- [x] 3.50 platform/settings-ui: delete the tests tagged only CFG-001.a, CFG-001.b, CFG-001.c, CFG-001.d, CFG-003.a, CFG-003.b, CFG-003.c, CFG-003.d, CFG-005.a, CFG-006.a, CFG-006.b, CFG-006.c, CFG-006.d, CFG-014.a
- [x] 3.51 platform/shared-data: write or update tests tagged SHR-001.a, SHR-001.b, SHR-004.a, SHR-004.b, SHR-005.a, SHR-005.b, SHR-008.a, SHR-008.b, SHR-008.c, SHR-010.a, SHR-011.a, SHR-011.b, SHR-011.c, SHR-011.d
- [x] 3.52 platform/storage-backends: write or update tests tagged STO-002.a, STO-002.b, STO-003.a, STO-003.b, STO-004.b, STO-006.a, STO-006.b, STO-006.d, STO-012.a, STO-012.c, STO-018.a, STO-018.b
- [x] 3.53 platform/storage-backends: delete the tests tagged only STO-005.a, STO-005.b, STO-005.c
- [x] 3.54 platform/system-health: write or update tests tagged HLT-004.a, HLT-008.b, HLT-010.a, HLT-010.b, HLT-012.a, HLT-012.b, HLT-012.c, HLT-013.a, HLT-013.b
- [x] 3.55 platform/system-health: delete the tests tagged only HLT-011.a, HLT-011.b, HLT-007.a, HLT-007.b, HLT-007.c, HLT-007.d, HLT-009.a
- [x] 3.56 platform/users-and-audit: write or update tests tagged USR-001.a, USR-001.b, USR-003.b, USR-004.a, USR-004.b, USR-004.c, USR-005.a, USR-005.c, USR-009.a
- [x] 3.57 platform/users-and-audit: delete the tests tagged only USR-007.a, USR-007.b
- [x] 3.58 platform/vault: write or update tests tagged VLT-005.a, VLT-005.b, VLT-005.c, VLT-006.a, VLT-006.c
- [x] 3.59 platform/web-access: write or update tests tagged WEB-001.b, WEB-002.b, WEB-003.a, WEB-003.b, WEB-004.a
- [x] 3.60 platform/web-ui: write or update tests tagged UIX-006.a, UIX-006.b, UIX-006.c, UIX-020.a, UIX-022.a, UIX-023.a, UIX-023.c, UIX-025.a, UIX-025.b, UIX-025.c, UIX-027.a
- [x] 3.61 platform/web-ui: delete the tests tagged only UIX-001.a, UIX-001.b, UIX-001.c, UIX-002.a, UIX-002.b, UIX-002.c, UIX-003.a, UIX-003.b, UIX-003.c, UIX-004.a, UIX-004.b, UIX-005.a, UIX-005.b, UIX-005.c, UIX-007.a, UIX-007.b, UIX-007.c, UIX-009.a, UIX-009.b, UIX-010.a, UIX-010.b, UIX-011.a, UIX-011.b, UIX-011.c, UIX-012.a, UIX-013.a, UIX-013.b, UIX-013.c, UIX-013.d, UIX-013.e, UIX-014.a, UIX-014.b, UIX-015.a, UIX-015.b, UIX-016.a, UIX-016.b, UIX-017.a, UIX-017.b, UIX-018.a, UIX-018.b, UIX-019.a, UIX-021.a, UIX-030.a
- [x] 3.62 tasks/calendar-export: write or update tests tagged CAL-002.a
- [x] 3.63 tasks/calendar-export: delete the tests tagged only CAL-004.a
- [x] 3.64 tasks/deadlines: delete the tests tagged only TSK-002.a
- [x] 3.65 tasks/todos: write or update tests tagged TDO-002.a, TDO-002.b, TDO-004.a, TDO-004.b, TDO-004.c, TDO-006.a, TDO-009.a

## 4. Tools and docs

- [x] 4.1 `scripts/ui preview` on the seeded world and the Vite dev server; `scripts/ui shots` by screen (DEV-004, DEV-005)
- [x] 4.2 Update `docs/ui.md`, `docs/architecture.md`, README and `openspec/config.yaml` (stack line) to describe the app only
- [x] 4.3 Mark ADR 0012 superseded by ADR 0018
- [x] 4.4 File a Backlog issue for each feature in the proposal's list (#245 to #258); each offers building the screen or deleting the logic

## 5. Finish

- [ ] 5.1 Build the frontend and run the whole-app e2e suite (`tests/e2e/whole/`)
- [ ] 5.2 Run `uv run python -m tools.gate`; every gate passes
