# Runbook: mail

autodo reads mail over IMAP (spec `mail/imap-source`) and sorts it (spec `mail/triage`). Reading opens
mailboxes with `EXAMINE` and fetches with `BODY.PEEK`. Until you turn on **Tidy this mailbox** it never marks,
labels or moves anything; with it on, the assistant may do so as far as the tools page allows (section 5). It
never deletes or sends mail. Each mailbox talks only to the server and port you enter. Nothing about a provider
is built in; the presets only fill in the form.

## 1. Connect a mailbox

Go to **Settings → Mailboxes** and pick a service:

| Preset | Server | Port | Security | Password |
|---|---|---|---|---|
| Proton Bridge | `127.0.0.1` | `1143` | STARTTLS | the password Bridge shows for the account, not your Proton password |
| Gmail | `imap.gmail.com` | `993` | TLS | an app password; needs 2-Step Verification on the Google account |
| Other IMAP server | your provider's | `993` | TLS | as your provider says |

Choose the scope new mail goes to, and whether to also keep the mail you send (the mailbox marked `\Sent`, else
one named `Sent`). A mailbox is tied to the computer it was added on; other computers show it as
`not reachable here`.

Press **Test**. A working connection shows `reachable` with the time taken, the number of messages in INBOX, the
sent mailbox it found, and whether moves are supported.

## 2. Trust a self-signed certificate (Proton Bridge, home servers)

If the server's certificate doesn't validate (Bridge's is self-signed for `127.0.0.1`), the test shows
`certificate not trusted yet` and the certificate's SHA-256 fingerprint. Compare it with what the server shows
(for Bridge: `cert export` in `bridge --cli`, then `openssl x509 -noout -fingerprint -sha256 -in cert.pem`),
then press **Trust this certificate**. The password is never sent before the certificate is trusted.

If the certificate later changes, every check fails with `certificate changed` and nothing logs in until you
trust the new one. Changing the server or port forgets the trusted certificate.

## 3. Reach Proton Bridge from the container

Bridge listens on the host's `127.0.0.1` only, so the container has to reach the host's loopback. Choosing
the **Proton Bridge** preset finds it on its own (spec CON-013): it tries `host.docker.internal`,
`host.containers.internal`, the address your browser reaches autodo from, and `127.0.0.1`, and fills in the first
one where Bridge answers. That covers Docker Desktop, Podman Desktop and Windows with `wslc`. When nothing answers,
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

## 4. What gets imported

- Only mail that arrives after you add the mailbox. To import older mail, enter a number of days (1 to 365) and
  press **Import older mail**: you see an estimate (`12 messages, 4 MB`) and confirm it. The next check imports
  them, marked `backfill`.
- The check runs every 15 minutes by default (`mail-sweep` on **System status**). Change it under
  **How often to check** (5 to 1440 minutes).
- Each message is kept once, byte for byte, in the encrypted object store, even if it is in INBOX and Sent or the
  server renumbers its mailboxes (Bridge does after a resync). It is identified by the server's `EMAILID` when it
  offers `OBJECTID`, else by its Message-ID, else by a hash of its bytes.
- HTML mail is shown as text. Nothing from a mail is loaded, so tracking pixels never fire.

## 5. Sorting and tidying

Every new mail in INBOX is sorted into `noise`, `fyi`, `action` or `document` by the `mail.triage` AI task
(**Settings → AI tasks**). An unsure answer (below the threshold, 0.7 by default) leaves the mail marked
`needs review`; set its category on the mail's page. Filter the **Mail** page by category or `needs review`.

Tidying is off for a new mailbox. Turn it on under **Mailboxes → Edit → Tidying**. It is refused until the
completed folder exists on the server. With it on, a sorted mail leads to these requests:

| Category | Requests |
|---|---|
| `noise` | mark read, move to the noise folder |
| `fyi` | scope label, mark read, move to the completed folder |
| `action` | scope label and `Action`, left unread in INBOX |
| `document` | scope label and `Document`, mark read, move to the completed folder |

The tools `mail.mark_read`, `mail.label` and `mail.move` start at **suggest**: each request waits on the mail's
page (with **Approve all** / **Reject all**) and on **Waiting for you**. Raise them per scope on the tools page.
`mail.create_mailbox` (a missing label or noise folder) always needs your approval. Undo any action from the
action log.

Labels and folders per server (the presets fill these in; every field stays editable):

| Server | Labels | Label prefix | Completed folder | Folder prefix |
|---|---|---|---|---|
| Proton Bridge | label mailboxes | `Labels/` | `\Archive` | `Folders/` |
| Gmail | label mailboxes | (none) | `\All` | (none) |
| Other IMAP | keywords | (none) | `\Archive` | (none) |

`\Archive` and `\All` mean "the mailbox the server marks that way", so a localised name doesn't matter. Label
mailboxes need `MOVE` and `UIDPLUS`; keywords need a server that keeps new keywords (`PERMANENTFLAGS` with `\*`).
**Test** says which of these the server supports. A server without `MOVE` gets no moves at all: they are never
emulated with copy and delete.

When backfilling, tick **Also tidy these** to sort and file the older mail too; otherwise it is only sorted.

## 6. Todos, filing and corrections

After sorting, each mail check also follows up what it sorted:

- **Todos.** An `action` mail is read once more (AI task **Find todos in mail**) for at most three things to do,
  each with a due date if the mail names one. They show on **Todos**, each linking back to its mail, and those due
  within 7 days show on Home under **Upcoming deadlines**. When the model is unsure, the todos wait under
  **Waiting for you** instead. When the last todo of an `action` mail is done or dismissed, the mail is marked
  read and moved to the completed folder (if tidying is on), through the usual mailbox actions.
- **Filing.** PDFs, JPEGs and PNGs attached to `fyi`, `action` and `document` mail are filed on **Documents**
  (AI task **Read a document's fields**): type, title, date, sender, amount and, for contracts, end date. Scans
  and photos are read by local OCR first; images shown inside the mail's text, such as logos, are not filed. A
  `document` mail's other attachments are filed without text, and a `document` mail without such a file files its
  text. Each document goes into a folder of its area (see the archive below).
  An unsure answer files the document as `other`, marked **needs review**. A contract with an end date becomes a
  deadline 60 days ahead and a todo **Decide on renewal**. Invoices are marked **finance candidate**.
- **Corrections teach the assistant.** Changing a mail's category, dismissing or editing a todo the assistant
  made, or correcting a document's fields records what went wrong (an episode in the scope's memory and
  `disagree` on the model's answer) and keeps the corrected answer as a personal test case for the models
  (**AI models → Scores**). Moving a mail back to the inbox in another mail app after autodo moved it out counts
  as a correction too; autodo then leaves that mail alone.

To stop any of this in a scope, set `todo.create` (adds a todo) or `archive.file` (files a document) to `off` on
the scope's page, under what the assistant may do. Undo a todo or a filing from **What the assistant did**; undoing a filing
removes the document from the list, the encrypted file stays (backups never delete).

## 7. Failures

| Shown | Meaning | What to do |
|---|---|---|
| `not reachable` | nothing answered at that server and port | see section 3; check the server is running |
| `login failed` | the server refused the user name or password | for Bridge, copy the password from `info` again |
| `certificate changed` | the server shows a different certificate | check why, then trust the new one (section 2) |
| `server does not offer STARTTLS` | the server would only take a plain-text password | use TLS, or fix the server |
| `message not found` | the mail was moved or deleted in another mail app before the action ran | nothing; the action is marked failed |
| `imap-test: 1 action failed` (run) | the server refused a write; the action shows the server's reply | check the folder exists and is writable |

A failed connection fails the `mail-sweep` run, is listed on Home under **Behind or unreachable**, and on
**System status**. Other mailboxes are still checked. A mailbox without a successful check for 2 hours is shown as
behind. Removing a mailbox stops the checks; its imported mail stays.
