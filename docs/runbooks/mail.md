# Runbook: mail, for maintainers

How autodo reads and tidies IMAP mailboxes (specs `mail/imap-source`, `mail/triage`). Connecting a mailbox, Gmail
app passwords, Proton Bridge and trusting its certificate are in the docs for users:
<https://autodo.now/docs/mail>.

Reading opens mailboxes with `EXAMINE` and fetches with `BODY.PEEK`. Until **Tidy this mailbox** is on, nothing is
marked, labelled or moved; mail is never deleted or sent. Each mailbox talks only to the server and port entered.
Nothing about a provider is built in; the presets only fill in the form. The password is never sent before the
server's certificate validates or is trusted, and changing the server or port forgets a trusted certificate.

## Reaching Proton Bridge from the container

Bridge listens on the host's `127.0.0.1` only, so the container has to reach the host's loopback. Choosing
the **Proton Bridge** preset finds it on its own (spec CON-013): it tries `host.docker.internal`,
`host.containers.internal`, the address your browser reaches autodo from, and `127.0.0.1`, and fills in the first
one where Bridge answers. Then it tries a Bridge container next to autodo, named `bridge`, `proton-bridge` or
`protonmail-bridge`, on port `143`, as on a NAS. That covers Docker Desktop, Podman Desktop, Windows with `wslc`
and a Compose project with Bridge as a second service. When nothing answers,
the preset says so: start Bridge, log in, and choose the preset again. The rest of this section is for setups
the preset can't reach:

- **Podman on Linux (pasta, the default):** start the container with `--network pasta:-T,1143`. The container's
  `127.0.0.1:1143` is then forwarded to Bridge. Keep the server `127.0.0.1`.
- **Docker Desktop or Podman Desktop (Windows, macOS):** use the server `host.docker.internal` (Docker) or
  `host.containers.internal` (Podman), port `1143`.
- **Docker Engine on Linux:** use `--network host`, or run a `socat` relay on the host that listens on the
  docker0 address and forwards to `127.0.0.1:1143`.

If the test shows `not reachable`: check that Bridge is running and logged in, that the port matches Bridge's
IMAP port (`info` in `bridge --cli`), and that the container was started with one of the options above.

## Importing

- New mail only, from when the mailbox was added; older mail (1 to 365 days back) is imported on request and
  marked `backfill`. The `mail-sweep` job checks every 15 minutes by default (5 to 1440).
- Each message is kept once, byte for byte, in the encrypted object store, even if it is in INBOX and Sent or the
  server renumbers its mailboxes (Bridge does after a resync). It is identified by the server's `EMAILID` when it
  offers `OBJECTID`, else by its Message-ID, else by a hash of its bytes.
- HTML mail is shown as text. Nothing from a mail is loaded, so tracking pixels never fire.

## Labels and folders per server

| Server | Labels | Label prefix | Completed folder |
|---|---|---|---|
| Proton Bridge | label mailboxes | `Labels/` | `\Archive` |
| Gmail | label mailboxes | (none) | `\All` |
| Other IMAP | keywords | (none) | `\Archive` |

`\Archive` and `\All` mean "the mailbox the server marks that way", so a localised name doesn't matter. Label
mailboxes need `MOVE` and `UIDPLUS`; keywords need a server that keeps new keywords (`PERMANENTFLAGS` with `\*`).
**Test** says which of these the server supports. A server without `MOVE` gets no moves at all: they are never
emulated with copy and delete.

With tidying on, only noise leaves `INBOX` when mail is sorted: it goes to the completed folder with the label
`Noise`. Other mail gets its labels and stays, until it is put away in autodo or its last todo is closed. Mail put
away while the server can't be reached moves at the next check.

Each check also lists which known messages are still in `INBOX`, with tidying on or off. Mail that left it in another
mail app counts as put away, and mail put away that is back in `INBOX` is for reading again. A run that finds `INBOX`
renumbered puts nothing away.

When backfilling, tick **Also tidy these** to sort and file the older mail too; otherwise it is only sorted.

## Failures

| Shown | Meaning | What to do |
|---|---|---|
| `not reachable` | nothing answered at that server and port | see "Reaching Proton Bridge" above; check the server is running |
| `login failed` | the server refused the user name or password | for Bridge, copy the password from `info` again |
| `certificate changed` | the server shows a different certificate | check why, then trust the new one |
| `server does not offer STARTTLS` | the server would only take a plain-text password | use TLS, or fix the server |
| `message not found` | the mail was moved or deleted in another mail app before the action ran | nothing; the action is marked failed |
| `imap-test: 1 action failed` (run) | the server refused a write; the action shows the server's reply | check the folder exists and is writable |

A failed connection fails the `mail-sweep` run, is listed on Home under **Behind or unreachable**, and on
**System status**. Other mailboxes are still checked. A mailbox without a successful check for 2 hours is shown as
behind. Removing a mailbox stops the checks; its imported mail stays.
