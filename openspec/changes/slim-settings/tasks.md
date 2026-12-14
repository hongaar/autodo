## 1. Backend
- [ ] 1.1 Rename `you.language` to `region.language`, group "Regional settings"; add `region.time_format` (`24h`, `12h`) to the shell answer (LNG-001.a, LNG-012.a, LNG-012.b)
- [ ] 1.2 Back office home: the Regional settings state line (CFG-007.a, CFG-037.b)
- [ ] 1.3 Connections answer carries the month's cost and limit; tests for the limit change and its audit (CFG-038.a)

## 2. Frontend
- [ ] 2.1 Settings: the table only, rows aligned, no short list or tabs (CFG-017.a-e)
- [ ] 2.2 Your profile: the Look group (CFG-039.a, UIX-030.a, UIX-030.c)
- [ ] 2.3 Regional settings section (CFG-037.a, CFG-037.b)
- [ ] 2.4 Connections cost row and sheet; Privacy link (CFG-038.a, CFG-012)
- [ ] 2.5 Every time of day follows `region.time_format` (LNG-012.a, LNG-012.b)
- [ ] 2.6 Gallery, docs/ui.md, docs/redesign, main prototype

## 3. Finish
- [ ] 3.1 Run `uv run python -m tools.gate`; every gate passes
