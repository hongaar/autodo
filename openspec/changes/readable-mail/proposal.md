# Readable mail

## Why
An opened mail is hard to read for most real mail. Its text is flattened, and every link's full address is
written after its words, so long tracking addresses fill the sheet and scroll it sideways. `In short` repeats
the subject when triage gave no gist. There is no way to open the mail at the person's mail provider, and the
side sheet stays 456 pixels wide on a wide screen with room to spare.

## What changes
- **A mail, for reading** (MIN-014, MIN-015, new): autodo builds a reading view from the mail itself (headings,
  paragraphs, list items, quotes, labels with their values) with links kept as their own words, and leaves out
  images, scripts, hidden preview text, spacers and a first line that repeats the subject. It is still never
  rendered as HTML, and nothing remote is loaded. The plain text used for triage and search (MIN-008) stays as is.
- **A mail, opened** (MTR-022): the API gives the reading view, and the gist only when there is one.
- **Opening a mail at its web mail** (MTR-026, new): the API gives the address that opens the mail in its web
  mail: Proton Mail by the message's Proton id (added by Proton Bridge), Gmail by its Message-ID.
- **An opened mail reads well** (MTR-027, new): the reading view, `In short` only with a gist,
  `Open in <web mail>`, links that open in a new tab and name their site when pointed at, nothing that scrolls
  sideways.
- **A mailbox's web mail** (CON-016, new): each mail connection says which web mail it has; the presets fill it in.
- **A sheet for reading grows with the window** (UIX-031, new): an opened mail or paper takes 40% of a wide
  window, from 456 to 720 pixels.

## Scenario IDs
| | IDs |
|---|---|
| Added | MIN-014.a, MIN-014.b, MIN-014.c, MIN-015.a, MIN-015.b, MTR-022.b, MTR-026.a, MTR-026.b, MTR-026.c, MTR-027.a, CON-016.a, CON-016.b, UIX-031.a |
| Modified | MTR-022.a (text for reading) |
| Removed | none |

## Constitution check
- **P1 (local runtime, declared hosts)**: no new outbound host. The web mail address and the links in a mail are
  only shown; the person's browser follows them when the person clicks. autodo itself makes no request.
- **P2 (no data in the repo)**: fixtures are synthetic (`example.com`, a made-up Proton id).
- **P3 (declared effects)**: opening a mail at the provider changes nothing in the mailbox.
- **Privacy**: mail is still never rendered as HTML and no remote resource is loaded, so opening a mail tells no
  sender that it was read. A link reaches its site (a tracker, if it is one) only when the person clicks it, as in
  any mail app.

No principle is violated. No new outbound host and no LLM egress.
