## 1. Constitution and docs

- [ ] 1.1 `docs/constitution.md`: P11 as written in the proposal, version 1.9 (change `flat-areas`)
- [ ] 1.2 ADR 0009: the decision describes flat areas with a default area; status line names `flat-areas`
- [ ] 1.3 `openspec/config.yaml` context, `docs/architecture.md`, `docs/ui.md`, `docs/capabilities.md` and the
      Purpose of `assistant/scopes`: areas are a flat list, no inheritance

## 2. Store and migration (SCP-011, SCP-012)

- [ ] 2.1 Test SCP-012.a, SCP-012.b and SCP-012.c on a synthetic nested database (`tests/integration/scopes/`)
- [ ] 2.2 Alembic revision: copy inherited module lists, autonomy levels, tuning settings and redaction profiles;
      add charter versions `From <name>:`; mark the default area or create `Household`; audit with actor
      `system`; drop `parent_id`
- [ ] 2.3 Ports and SQLite store: no `parent_id`, no `move_scope`; the default mark with a partial unique index
- [ ] 2.4 Tests SCP-011.a to SCP-011.d; setup creates `Household` (`Huishouden` in Dutch) marked default; making
      another area the default; things without an area go to the default area

## 3. Flat areas in the service and old pages (SCP-002, SCP-013, SCP-014, SCP-015)

- [ ] 3.1 Retag SCP-001.c–d, SCP-004.c, SCP-005.c tests to SCP-013.b–c, SCP-014.b, SCP-015.c; write SCP-013.a,
      SCP-014.a, SCP-015.a, SCP-015.b and SCP-002.a–c; drop the tests of retired scenarios
- [ ] 3.2 Remove `core/scopes/tree.py` and every walk up or down; effective context is the area's own
- [ ] 3.3 Old scopes pages: no parent field, no Move; removing the default area is refused

## 4. Settings per area, not inherited

- [ ] 4.1 AUT-013.a–d (retag AUT-003.c–e), AUT-006 unchanged in tests
- [ ] 4.2 TUN-017.a, TUN-018.a, TUN-005 with examples of the item's area only
- [ ] 4.3 RED-008.a–b (retag RED-006.c)
- [ ] 4.4 VAT-019.a: each area that enables `vat` files its own return

## 5. Lists and orderings

- [ ] 5.1 NW-010.a; ACT-003 and ACT-006, TDO-002, TSK-002.a: one area or all areas, naming the areas
- [ ] 5.2 MEM-013.a–e (retag MEM-006.a–c, e; write .d); MEM-009 own area first
- [ ] 5.3 CHT-001 falls back to the default area; CHT-016.a, SRH-006.b, MTR-016.b with flat areas
- [ ] 5.4 UIX-002.c, UIX-014.a–b, UIX-015.a, UIX-019.a; UIX-030.a (retag UIX-008.a)

## 6. Finish

- [ ] 6.1 Synthetic world and fixtures: no nested scopes anywhere in `tests/fixtures/synthetic/` or `tools/world`
- [ ] 6.2 `uv run python -m tools.spec_trace --change flat-areas` passes (push checks); full gate in wave 2:
      `uv run python -m tools.gate`
