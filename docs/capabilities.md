# Capability registry

This file assigns each capability its spec path and requirement ID prefix (ADR 0001). The content of each
capability is described in its GitHub issues and OpenSpec changes. Its requirements live in
`openspec/specs/<path>/spec.md` once the first change for it is archived.

ID conventions: `### Requirement: <PREFIX>-<NNN> <name>`, then `#### Scenario: <PREFIX>-<NNN>.<a…> <name>`. To
find the next free number for a prefix, run `grep -rho "<PREFIX>-[0-9]\{3\}" openspec/`. IDs are never reused or
renumbered.

## Registry

"Living" means a spec already exists in `openspec/specs/`. "Step" is historical: the numbered roadmap
step that created or changed the capability, from before work became iterative ([roadmap.md](roadmap.md)). New
rows put the issue that creates the capability there (`#n`), or `—`.

| Path | Prefix | Status | Step |
|---|---|---|---|
| `platform/spec-tooling` | SPT | living | — |
| `platform/repo-guardrails` | GRD | living | — |
| `platform/container-runtime` | CTR | living | 1 (modified) |
| `platform/web-access` | WEB | living | 1 (modified) |
| `platform/scheduler-jobs` | JOB | living | 1 (modified), 3 (`memory-update` job) |
| `platform/system-health` | HLT | living | 1 (modified) |
| `platform/vault` | VLT | living | 1 |
| `platform/users-and-audit` | USR | living | 1 |
| `platform/settings-ui` | CFG | living | 1 |
| `platform/storage-backends` | STO | living | 1 (port, `local_dir`), 7c (cloud sync, `proton_drive`, `google_drive`; change `storage-drivers-sync`), 9 (inbox ability; change `file-inbox-source`) |
| `platform/dev-loop` | DEV | living | 1 |
| `platform/connections` | CON | living | 2 (model connections, bindings), 5 (mail connections, health page) |
| `platform/shared-data` | SHR | living | 7c (change `cloud-sharing-lease`) |
| `platform/web-ui` | UIX | living | 4b |
| `platform/web-api` | API | living | #195 (change `redesign-base`) |
| `platform/language` | LNG | living | #32 (change `dutch-language`) |
| `platform/settings-store` | SET | planned | #203 (change `settings-store`) |
| `platform/backup-restore` | BAK | retired | 1, 6; retired in 7c (change `storage-drivers-sync`, replaced by STO-005 to STO-015) |
| `llm/gateway` | LLM | living | 2, 4 (escalation pause) |
| `llm/redaction` | RED | living | 2, 3 (scope overrides) |
| `llm/scoring` | MSC | living | 2, 4 (feedback, agreement, personal eval cases) |
| `assistant/scopes` | SCP | living | 3 |
| `assistant/memory` | MEM | living | 3, 4 (subject anchors, `memory.change` under autonomy) |
| `assistant/tools-and-autonomy` | AUT | living | 4 |
| `assistant/action-log` | ACT | living | 4 |
| `assistant/links` | LNK | living | 4 |
| `assistant/subjects` | SBJ | living | 4 |
| `assistant/chat` | CHT | living | 4 |
| `assistant/search` | SRH | living | #21 (change `search-everything`) |
| `assistant/briefing` | BRF | living | 4 |
| `assistant/tuning` | TUN | living | #112 (change `tuning`) |
| `mail/imap-source` | MIN | living | 5 |
| `mail/triage` | MTR | living | 5, 7 (statements from mail) |
| `mail/mailbox-actions` | MBX | living | 5 |
| `tasks/todos` | TDO | living | 5 (from mail), 6 |
| `tasks/deadlines` | TSK | living | 6 |
| `tasks/calendar-export` | CAL | living | 6 |
| `documents/archive` | ARC | living | 5 (minimal), 6, 7 (VAT lines in the extraction) |
| `ingestion/ingestion-core` | ING | living | 1 (modified), 5 |
| `ingestion/file-inbox` | INB | living | 9 (change `file-inbox-source`) |
| `ledger/accounts-ledger` | LED | living | 1 (spec retired), 7 (changes `ledger-camt053`, `ledger-mt940`) |
| `sources/camt053` | SCM | living | 7 (change `ledger-camt053`) |
| `sources/mt940` | SMT | living | 7 (change `ledger-mt940`) |
| `accounting/reconciliation` | REC | living | 7 (change `reconcile-invoices`) |
| `accounting/vat-reporting` | VAT | living | 7 (change `vat-return`) |
| `finance/net-worth` | NW | living | 7 (change `net-worth`) |
| `finance/fx-rates` | FX | living | 7 (change `fx-rates`) |
| `platform/releases` | REL | living | 5b (ADR 0013) |
| `platform/launcher` | LCH | living | 5b (ADR 0013) |
| `site/website` | WWW | living | 5b (ADR 0013) |

## Reserved for later

These capabilities and prefixes come from the earlier backlog. Their path and prefix are reserved so the domain
notes stay findable. The full stub text is in git history (`git show cfd224d:docs/capabilities.md`). A change
that picks one up confirms its path and prefix here.

| Path | Prefix |
|---|---|
| `sources/enable-banking` | SEB |
| `sources/triodos` | STR |
| `sources/wise` | SWI |
| `sources/revolut-business` | SRB |
| `sources/trading212` | ST2 |
| `sources/peaks` | SPK |
| `sources/pensions` | SPE |
| `sources/manual-assets` | SMA |
| `finance/categorisation` | CAT |
| `finance/budgeting` | BUD |
| `documents/personal-records` | PRC |
| `documents/letters` | LTR |
| `accounting/documents` | DOC |
| `accounting/sales-invoicing` | INV |
| `accounting/dga-current-account` | RCA |
| `accounting/year-end` | YE |
| `accounting/accountant-export` | ACX |
| `platform/browser-fetch-harness` | BRW |

New sources and storage drivers follow the `sources/<name>` and `storage/<name>` patterns. Each change that adds
one also adds its prefix to this file.

## Retired

Retired prefixes are never reused:
- **SCO** (`platform/scopes-and-users`): hard-coded scope kinds and CLI users. Replaced by `platform/users-and-audit`
  [USR] and `assistant/scopes` [SCP] (ADR 0009). The spec was removed in step 1 (`platform-reset`).
- **SAB** (`sources/abn-amro`): CAMT.053 is a standard, not one bank's format. Replaced by `sources/camt053`
  [SCM] (change `ledger-camt053`). SAB-001 to SAB-003 were retired in step 1; no SAB ID is used again.
- **SEC** (`platform/secrets`): the `pass`-backed secret store. Replaced by `platform/vault` [VLT] (ADR 0006). The
  spec was removed in step 1 (`platform-reset`).

Retired IDs: every requirement and scenario ID that a change removes stays retired, including IDs under prefixes
that remain in use. Step 1 retired LED-001 to LED-007, SAB-001 to SAB-003, ING-001 to ING-008, JOB-003 and
HLT-001, HLT-002, HLT-003 and HLT-005, with all their scenarios. Step 7 continues at LED-008; the CAMT.053 source starts at SCM-001.
