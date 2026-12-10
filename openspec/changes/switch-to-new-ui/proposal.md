## Why

The new app (ADR 0018) now has every main screen: Today, Mail, Papers, Money, Find, the receipt, Settings,
First run and the Back office. It still lives at `/next/` behind `AUTODO_NEXT_UI`, next to the old
server-rendered pages, their templates, the daisyUI and Tailwind styles and their build. Keeping both means two
UIs to test, two sets of texts and a spec full of pages nobody will use. Issue #205 switches over: the app at the
root, and the old UI gone.

## What Changes

- The app and its API are served at the root. `/next/` and the `AUTODO_NEXT_UI` switch are gone; a reload on any
  screen's address opens that screen. Login, logout, setup and recovery are screens of the app talking to the API.
- The old pages, their routes, templates, styles, daisyUI, Tailwind, `tools.ui_build`, `tools.ui_preview` and the
  `ui-assets` gate are removed. The server keeps only `/api/`, `/healthz`, `/tls` with its CA downloads, and the
  calendar feed.
- **Logic stays, screens come later.** Where an old page was the only way to reach some logic (the VAT return,
  reconciliation, net worth, exchange rates, folders, the audit log), the logic and its rules stay, specified and
  tested without a page. Each feature that lost its screen gets a Backlog issue (list below).
- Requirements about old pages are **removed** with a reason and a migration; requirements that only named a page
  are **modified** to say what happens, not where it is shown. Where a scenario had to go, its requirement is removed
  and comes back under a new ID, since IDs are never reused.
- `scripts/ui preview` and `scripts/ui shots` work on the app with the synthetic world (DEV-004, DEV-005).
- Docs: `docs/ui.md`, `docs/architecture.md`, README and ADR 0012 (superseded by ADR 0018) describe the app only.
- No migration path (rc data is wiped before install).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

42 capabilities change: accounting/reconciliation, accounting/vat-reporting, assistant/action-log,
assistant/briefing, assistant/chat, assistant/links, assistant/memory, assistant/scopes, assistant/search,
assistant/subjects, assistant/tools-and-autonomy, assistant/tuning, documents/archive, finance/fx-rates,
finance/net-worth, ingestion/file-inbox, ledger/accounts-ledger, llm/gateway, llm/redaction, llm/scoring,
mail/imap-source, mail/mailbox-actions, mail/triage, platform/connections, platform/container-runtime,
platform/dev-loop, platform/language, platform/releases, platform/scheduler-jobs, platform/settings-store,
platform/settings-ui, platform/shared-data, platform/storage-backends, platform/system-health,
platform/users-and-audit, platform/vault, platform/web-access, platform/web-api, platform/web-ui,
tasks/calendar-export, tasks/deadlines, tasks/todos.

Requirements: 202 modified, 20 renamed, 70 removed, 10 added (under new IDs).

- **Removed:** ACT-004, ACT-006, BRF-001, BRF-002, BRF-003, BRF-004, BRF-005, CAL-004, CFG-001, CFG-003, CFG-005, CFG-006, CFG-014, CHT-004, CHT-005, CHT-008, CHT-009, CHT-010, CHT-011, CHT-012, CHT-013, CHT-014, HLT-007, HLT-009, HLT-011, INB-006, JOB-005, LED-013, LNG-005, LNG-007, LNK-004, MIN-007, MSC-004, MTR-007, MTR-017, MTR-018, REC-007, REC-008, REL-008, REL-020, SBJ-007, SCP-008, SET-003, SET-006, SRH-005, STO-005, TSK-002, TUN-007, TUN-011, TUN-015, UIX-001, UIX-002, UIX-003, UIX-004, UIX-005, UIX-007, UIX-009, UIX-010, UIX-011, UIX-012, UIX-013, UIX-014, UIX-015, UIX-016, UIX-017, UIX-018, UIX-019, UIX-021, UIX-030, USR-007
- **Added:** CHT-021 (from CHT-010), HLT-012 (HLT-007), HLT-013 (HLT-011), MTR-025 (MTR-017), REL-022 (REL-020),
  SET-011 (SET-006), SET-012 (SET-003), STO-018 (STO-005), TUN-019 (TUN-015), USR-009 (USR-007)
- **Renamed:** ACT-003, API-001, ARC-005, CFG-020, CFG-021, CHT-001, CON-001, CON-008, DEV-005, HLT-010, JOB-004, LNG-008, MEM-013, MIN-008, REL-017, TDO-002, UIX-022, USR-001, VAT-014, VAT-015

### Scenario IDs

**Added (18):** CHT-021.a, TUN-019.a, MTR-025.a, REL-022.a/b, SET-012.a/b, SET-011.a, CFG-020.d/e, STO-018.a/b, HLT-013.a/b, HLT-012.a/b/c, USR-009.a

**Modified (292):** REC-009.a, VAT-008.a/b, VAT-009.a, VAT-010.a/b, VAT-011.a, VAT-012.a, VAT-013.a, VAT-014.a, VAT-015.a/b, VAT-016.a, VAT-019.a, ACT-003.a/d, ACT-005.b/c, ACT-008.a, BRF-006.a, CHT-002.a, CHT-001.a/b, CHT-003.a/b/c, CHT-006.a/b, CHT-007.a, LNK-003.a, MEM-002.b, MEM-003.a, MEM-005.a, MEM-007.c, MEM-008.b, MEM-011.a/c, MEM-013.a/c/d/e, SCP-007.a, SCP-002.a/b/c, SCP-013.a/b, SCP-014.a/b, SCP-015.c, SRH-006.a/c, SRH-007.b, SRH-008.b, SRH-010.a, SRH-012.d, SBJ-001.a, SBJ-002.a, SBJ-003.a, SBJ-006.a, AUT-001.a/b, AUT-010.e, AUT-013.a/b/d, TUN-001.a, TUN-003.a, TUN-006.a, TUN-008.a/b, TUN-010.a, TUN-016.a, TUN-017.a, TUN-018.a, ARC-004.a, ARC-005.a, ARC-006.a/b, ARC-009.b, ARC-010.a, ARC-011.a/c, ARC-012.a, FX-001.a/b, FX-003.a, FX-005.a/b, NW-001.a, NW-002.a/b, NW-003.a/b, NW-004.a, NW-006.a, NW-007.a, NW-008.a/b, NW-009.a/b, NW-010.a, INB-002.a, INB-003.c/d, INB-005.a/c, LED-011.a, LED-014.b, LED-015.a/b, LLM-001.a, LLM-002.a/c, LLM-006.b, LLM-007.c/d, LLM-009.a/b, LLM-012.a, LLM-016.a/b/c/d, LLM-017.e, LLM-018.a, RED-003.b, RED-008.b, MSC-002.a, MSC-003.a/b, MIN-009.a/d, MIN-002.b, MIN-003.b, MIN-006.a/c, MIN-008.a/b/c, MIN-010.a/b/c, MBX-002.a, MBX-004.c, MTR-003.a, MTR-010.d, MTR-015.a/b, MTR-016.a/b, CON-001.a/b/c, CON-002.c, CON-003.a/b/c, CON-004.a, CON-005.a/b/c/d, CON-006.a/b, CON-007.a/c, CON-008.a/b/c, CON-009.a/b/d, CON-010.a/b/c, CON-011.a/b/c/d/e, CON-012.a/b/c, CON-013.a, CON-015.a/b/c, CTR-002.a, CTR-004.a, CTR-005.a, CTR-008.b/c/f, DEV-004.a/b, DEV-005.a, LNG-001.a/b/c, LNG-002.a/b/c/d, LNG-006.a/b, REL-001.a, REL-007.b, REL-017.a/b/c/d, REL-019.a/b/c/d, REL-021.a/b, JOB-004.a/b/c, JOB-006.a, CFG-011.b/c, CFG-020.a/b, CFG-021.a, SHR-001.a/b, SHR-004.a/b, SHR-005.a/b, SHR-008.a/b/c, SHR-010.a, SHR-011.a/b/c/d, STO-002.a/b, STO-003.a/b, STO-004.b, STO-006.a/b/d, STO-012.a/c, HLT-004.a, HLT-008.b, HLT-010.a/b, USR-001.a/b, USR-003.b, USR-004.a/b/c, USR-005.a/c, VLT-005.a/b/c, VLT-006.a/c, WEB-001.b, WEB-002.b, WEB-003.a/b, WEB-004.a, UIX-006.a/b/c, UIX-020.a, UIX-022.a, UIX-023.a/c, UIX-025.a/b/c, UIX-027.a, CAL-002.a, TDO-002.a/b, TDO-004.a/b/c, TDO-006.a, TDO-009.a

**Removed (152):** REC-007.a/b, REC-008.a/b, ACT-004.a, ACT-006.a, BRF-001.a/b, BRF-002.a/b, BRF-003.a/b, BRF-004.a/b/c, BRF-005.a/b, CHT-010.a/b, CHT-004.a/b/c, CHT-005.a, CHT-008.a/b/c/d, CHT-009.a/b/c, CHT-011.a/b/c/d, CHT-012.a/b/c, CHT-013.a/b, CHT-014.a/b/c/d, LNK-004.a, SCP-008.a/b, SRH-005.a/b, SBJ-007.a, TUN-015.a, TUN-007.a, TUN-011.a, INB-006.a/b, LED-013.a/b/c, MSC-004.a/b, MIN-007.a/b, MTR-017.a/b, MTR-007.a/b, MTR-018.a, LNG-005.a, LNG-007.a/b/c, REL-020.a/b/c, REL-008.a/b/c/d, JOB-005.a, SET-003.a/b, SET-006.a, CFG-001.a/b/c/d, CFG-003.a/b/c/d, CFG-005.a, CFG-006.a/b/c/d, CFG-014.a, STO-005.a/b/c, HLT-011.a/b, HLT-007.a/b/c/d, HLT-009.a, USR-007.a/b, UIX-001.a/b/c, UIX-002.a/b/c, UIX-003.a/b/c, UIX-004.a/b, UIX-005.a/b/c, UIX-007.a/b/c, UIX-009.a/b, UIX-010.a/b, UIX-011.a/b/c, UIX-012.a, UIX-013.a/b/c/d/e, UIX-014.a/b, UIX-015.a/b, UIX-016.a/b, UIX-017.a/b, UIX-018.a/b, UIX-019.a, UIX-021.a, UIX-030.a, CAL-004.a, TSK-002.a

## Features that lose their screen (Backlog issues filed at apply)

The logic of each stays and is tested; only the screen is missing. Each issue keeps two ways open (owner's
decision, 2026-12-10): build the screen, or delete the backend logic instead of bringing the feature back.

- The VAT return: the return with its explanations, documents that need attention, the CSV export, editing VAT lines
- Reconciliation: proposed links to confirm or dismiss, linking a payment by hand
- Net worth: holdings, valuations and the overview; the exchange rates list
- Folders: create, rename, move and remove; supersedes links; removing a paper
- Areas: add, rename, modules, charter
- A connection's details: editing, trusting a self-signed mail certificate, tidying, backfill, prices
- Cloud sharing: lease, handover, fork and replace
- Tuning (examples and the labelling list) and editing memory in detail; merging and moving subjects
- The audit log beyond the latest 100, starting a job by hand, the scoreboard
- The calendar link (the feed keeps working), What's new, replacing the recovery key, item links
- A list of all file inbox files

## Constitution check

- **P1 (local only), P5 (egress):** no new outbound host and no new LLM egress. The app is served by the instance
  itself; it loads nothing from elsewhere (WEB-003).
- **P2 (privacy):** synthetic fixtures only; the preview and shots tools refuse real instances (DEV-004, DEV-006).
- **P3, P7 (effects):** no effect changes; every action still goes through the action log.
- **P4 (traceability):** every number keeps its source; only where it is shown changes.
- **P9 (spec first):** this change is the spec for the switch; removed requirements say where their behaviour went.
- **P11 (areas are data):** unchanged.

No principle is violated.

## Impact

- Code: `src/autodo/adapters/web/` loses the page routers, `templates/`, `styles/`, `static/`, the text table and
  formatters; `next_app.py` serves the app at `/`; `frontend/` builds with base `/`. `tools/ui_build`,
  `tools/ui_preview` and `tools/ui_texts` go; `scripts/ui` uses `tools.world` and the Vite dev server.
- Tests: `tests/integration/web/` and the old browser tests go. Tests of logic that ran through a page move to
  the core service or the API. The whole-app e2e suite (`tests/e2e/whole/`) becomes the UI suite.
- Gate: the `ui-assets` gate goes; Tailwind and daisyUI leave `package.json`.
- Docs: `docs/ui.md`, `docs/architecture.md`, README, `openspec/config.yaml` (stack line), ADR 0012 superseded.
