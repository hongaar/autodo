# Update autodo from the web interface

## Why
autodo says when a newer version exists, but installing it takes a terminal on a laptop, or Stop and Build in
Container Manager on a NAS (#540). The owner wants a button in the web interface, without anything on the host that wakes
up every minute for something that happens weekly at most.

## What changes
- **Windows and Linux launcher:** the launcher registers an `autodo://` link for the current user. The **Update** button
  opens it, the launcher asks to confirm and runs the normal `autodo upgrade`. Nothing runs between updates.
- **Synology NAS:** the **Update tonight** button leaves a note. A script the user adds to DSM's Task Scheduler runs once a
  night, updates only when it finds the note, and goes back when the new version doesn't start.
- **Anywhere else** (another device, the launcher inside WSL, started by hand): the steps instead of a button.
- A newer version also shows on Today, under the cards, until someone puts it away (owner's decision, 2026-12-25).

autodo still downloads and installs nothing and never reaches the container runtime. The host picks the version.

## Constitution
Changes **P1** and **P14**; needs the owner's explicit approval. New version: 1.18.

- **P1**, in the paragraph on the release check:
  - now: "Upgrading stays with the host launcher (P14), which looks for updates when a user runs it."
  - new: "Upgrading happens on the host (P14), by the launcher or by a task the user set up there. A user may ask for it in
    the UI. The app only passes on that an update is wanted, never which version or how."
- **P14**, on the launcher:
  - now: "It keeps its own settings file and nothing else on the host, apart from mounting the one folder a user names for
    the readable copy of the papers, …"
  - new: "It keeps its own settings file on the host and one link, registered for the current user, that lets the UI start an
    upgrade the user then confirms. It keeps nothing else there, apart from mounting the one folder …"
- **P14**, on what happens outside the UI:
  - now: "Installing, upgrading and removing the app, starting the container, and reading the one-time setup token from its
    log are the only steps outside it. They need either the launcher or the runtime's own commands."
  - new: the same, followed by "An upgrade can be asked for in the UI, but the host carries it out."

P3 and P16 are untouched: an update moves no money and is a user's action, not the assistant's. P8 holds: the state is
copied before each update. No new outbound host and no LLM egress.

## Scenarios
- Added: LCH-025.a to .d, LCH-026.a to .d, REL-024.a to .d, REL-025.a to .d, REL-026.a to .d, REL-027.a to .d,
  CTR-011.a to .c
- Modified: LCH-017.a, REL-022.a
- Removed: none

## Not in this change
- The link when the launcher runs inside WSL: the browser is on the Windows side there.
- Updating Ollama or Proton Bridge on the NAS.
- Updating without anyone asking.
