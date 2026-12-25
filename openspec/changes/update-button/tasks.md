# Tasks

## 0. Before building (with the owner)
- [ ] 0.1 Windows: the link starts the launcher from Edge and Chrome, without administrator rights
- [ ] 0.2 NAS: the script updates and goes back, and Container Manager keeps the project
- [ ] 0.3 Linux: the link opens a terminal window on GNOME and KDE

## 1. Launcher
- [ ] 1.1 Tests for LCH-025.a to .d and LCH-017.a, then register and remove the link in both launchers
- [ ] 1.2 Tests for LCH-026.a to .d, then the command behind the link

## 2. App
- [ ] 2.1 Tests for CTR-011.a to .c, then the note and `autodo update-wanted`
- [ ] 2.2 Tests for REL-022.a, REL-025.a to .d and REL-026.a to .d, then the API and This installation
- [ ] 2.3 Tests for REL-024.a to .d, then the notice on Today
- [ ] 2.4 English and Dutch texts, the gallery, `docs/design/` and the main prototype

## 3. NAS
- [ ] 3.1 Tests for REL-027.a to .d with a fake `docker`, then the script
- [ ] 3.2 The NAS guide (its "can't be undone" note included) and the getting started guide

## 4. Finish
- [ ] 4.1 Constitution v1.18, ADR 0013, `docs/runbooks/container.md`, changelog fragment
- [ ] 4.2 `uv run python -m tools.gate`, every gate passes
