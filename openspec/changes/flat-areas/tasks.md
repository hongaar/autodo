## 1. Constitution and docs

- [x] 1.1 `docs/constitution.md`: P11 as written in the proposal, version 1.10 (change `flat-areas`)
- [x] 1.2 ADR 0009: the decision describes flat areas with a default area; status line names `flat-areas`
- [x] 1.3 `openspec/config.yaml` context, `docs/architecture.md`, `docs/ui.md`, `docs/capabilities.md` and the
      Purpose of `assistant/scopes`: areas are a flat list, no inheritance

## 2. Store and default area (SCP-011)

- [x] 2.1 Alembic revision (next free number after 0027): drop `parent_id`, add the default mark; no data
      conversion
- [x] 2.2 Fixtures and tests that build nested scopes build flat areas instead
- [x] 2.3 Ports and SQLite store: no `parent_id`, no `move_scope`; the default mark with a partial unique index
- [x] 2.4 Tests SCP-011.a to SCP-011.d; setup creates `Household` (`Huishouden` in Dutch) marked default; making
      another area the default; things without an area go to the default area

## 3. Flat areas in the service and old pages (SCP-002, SCP-013, SCP-014, SCP-015)

- [x] 3.1 Retag SCP-001.c–d, SCP-004.c, SCP-005.c tests to SCP-013.b–c, SCP-014.b, SCP-015.c; write SCP-013.a,
      SCP-014.a, SCP-015.a, SCP-015.b and SCP-002.a–c; drop the tests of retired scenarios
- [x] 3.2 Remove `core/scopes/tree.py` and every walk up or down; effective context is the area's own
- [x] 3.3 Old scopes pages: no parent field, no Move; removing the default area is refused

## 4. Settings per area, not inherited

- [x] 4.1 AUT-013.a–b (retag AUT-003.c), AUT-006 unchanged in tests
- [x] 4.2 TUN-017.a, TUN-018.a, TUN-005 with examples of the item's area only
- [x] 4.3 RED-008.a–b (retag RED-006.c)
- [x] 4.4 VAT-019.a: each area that enables `vat` files its own return
- [x] 4.5 AUT-013.c–d, once `do-it-tell-me-after` has built the kind's level (AUT-010) on `redesign`

## 5. Lists and orderings

- [x] 5.1 NW-010.a; ACT-003 and ACT-006, TDO-002, TSK-002.a: one area or all areas, naming the areas
- [x] 5.2 MEM-013.a–e (retag MEM-006.a–c, e; write .d); MEM-009 own area first
- [x] 5.3 CHT-001 falls back to the default area; CHT-016.a, SRH-006.b, MTR-016.b with flat areas
- [x] 5.4 UIX-002.c, UIX-014.a–b, UIX-015.a, UIX-019.a; UIX-030.a (retag UIX-008.a)

## 6. Finish

- [x] 6.1 Synthetic world and fixtures: no nested scopes anywhere in `tests/fixtures/synthetic/` or `tools/world`
- [ ] 6.2 `uv run python -m tools.spec_trace --change flat-areas` passes (push checks); full gate in wave 2:
      `uv run python -m tools.gate`
