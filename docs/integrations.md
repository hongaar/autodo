# Integrations

Status: researched 2026-11-29, updated for constitution v1.0 on 2026-12-02. **Treat every claim as "verify
before relying on it".** When an adapter's spec is
written, re-check its row against the vendor docs and update this table.

Order of preference per source: (1) official API or PSD2 aggregator, (2) a structured export dropped into the
inbox, (3) the browser-fetch harness (read-only, opt-in, see constitution P7).

| Institution | 1. API / aggregator | Auth & renewal | 2. Export fallback | 3. Computer use? | Recommendation |
|---|---|---|---|---|---|
| **ABN AMRO** (current/savings) | Enable Banking covers ABN AMRO. Credit cards are **not** in PSD2 scope ([EB NL][eb-nl]) | Redirect + SCA. Consent is valid for at most 180 days: the EBA RTS change, which Dutch banks applied in Jul 2023 ([ASN AIS doc][asn-ais]). Warn 14 days ahead. | PDF, TXT, MT940, XLS, **CAMT.053**, up to 18 months back ([ABN download][abn-dl]) | No | Enable Banking (SEB) for nightly fetches; a CAMT.053 file for older history. |
| **Triodos** (current/savings) | Enable Banking covers it, using a redirect flow with SCA in the Triodos app ([EB NL][eb-nl]) | Same as above, ≤180 days | MT940, **CAMT.053** ([Yuki][yuki-tri], [Informer][inf-tri]) | No | Enable Banking (SEB); a CAMT.053 file for older history. |
| **Wise** (personal and business) | Enable Banking lists Wise in about 30 EEA countries and the UK, personal and business profiles. Wise's own personal token can't read EU/UK statements ([personal tokens][wise-pt]) | As any Enable Banking bank: ≤180 days | Statement export from the web app | No | Enable Banking (SEB), with the business-account warning for a business profile. |
| **Revolut Business** | **Own Business API**: an API key made in the API Console with only the read permissions ([Revolut][rev]) | The key doesn't expire; a refused key needs a new one | CSV/PDF statement | No | Revolut Business API with a read-only key (SRB). |
| **Trading 212** | Official Public API (beta), Invest and Stocks ISA accounts only: a key with its secret, with a permission per kind of data ([docs][t212], [key help][t212-key]) | The key doesn't expire; a refused key needs a new one | CSV export from the app | No | Public API with a read-only key (ST2). |
| **Peaks** (personal and business investment accounts) | No public API found. Peaks offers a *Zakelijke Beleggingsrekening*, opened from a personal account ([Peaks BV][peaks-bv], [bank.nl][peaks-zak]) | — | Unclear: in-app overviews or PDF (**verify in the app**) | Maybe later (Peaks is app-first) | Monthly manual valuation snapshot, plus PDF parsing if a PDF is available. A 31 Dec snapshot is required for the year-end package. Deposits are linked to bank transactions. |
| **ABP** | No API found | DigiD (human only) | Yearly UPO PDF via MijnABP ([ABP][abp]) | **No**: DigiD is never automated | Use mijnpensioenoverzicht instead. Use the ABP PDF only for detail. |
| **mijnpensioenoverzicht.nl** | No API. **Download as PDF and/or XML** ([MPO][mpo]) | DigiD (human) | XML (preferred), PDF | No | Yearly XML drop per person. It covers ABP and the other funds in one file. |
| **Property / mortgage / loans** | — | — | Lender's annual statement PDF, WOZ notice | No | Manual-assets capability: valuations and liabilities, with mortgage repayments linked from bank transactions. |
| **Proton Mail** | No public mail API. **Proton Mail Bridge** (paid plan) provides local IMAP/SMTP. It officially supports Ubuntu LTS and needs a secret-service or `pass` keyring ([Bridge for Linux][bridge]). A headless `--cli` mode is reported (verify) ([Mailpilot][mailpilot]) | Log in to Bridge once, then the session persists | Proton's export tool (.eml) for a one-off backfill | No | Bridge in WSL with `pass`. Rejected: hydroxide (unofficial, IMAP still work in progress). |

## Trading 212 (ST2)
- The key needs three permissions: account data, dividend history and transaction history. autodo calls only the
  account summary and the two histories, each with `GET`; the adapter refuses anything else before sending.
- The histories come in pages of 50 and allow 20 requests a minute. autodo waits as the `x-ratelimit-*`
  headers say.
- The documentation leaves open whether a withdrawal's amount is negative, in which order a history comes and
  whether `totalValue` includes cash. autodo goes by the kind, checks the order itself, and adds up investments and
  cash.

## Enable Banking (SEB)
- autodo uses the restricted (free) mode: the user makes an Enable Banking application once, uploads the public
  half of a key pair autodo makes, and pastes the application id. The private key stays in the vault.
- Restricted mode only fetches accounts linked to the application, and the number of linked accounts may be
  capped ([linked accounts][eb-linked]). One application per household ([Actual Budget notes][actual-eb]).
- Restricted mode is for personal use. Business accounts work, but count as evaluation, so the area picker says
  so for each business account. Revolut Business goes through its own API instead.
- A permission lasts at most 180 days; autodo puts a renewal card on Today two weeks ahead. Background fetches
  are limited to about four a day per account, so autodo fetches once a night, plus Fetch now.
- An account without an IBAN (a savings pot, a currency balance) is kept by its `identification_hash`, which stays
  the same after a renewal; `uid` does not. `cash_account_type` `SVGS` makes it a savings account.
- Which accounts a bank passes on is up to the bank: PSD2 covers payment accounts, so many savings accounts and
  every investment account stay out. Those are kept by hand on the Money screen (NW-011).

## Cloud storage (ADR 0017)
- **Proton Drive:** the official **Proton Drive CLI**, a standalone binary pinned in the image. Its session lives
  in the vault and is handed over per call in a memory-only folder (`unsafe_file` store); its traffic goes
  through autodo's allowlisting proxy ([download][pd-cli], [offsite guide][pd-guide]), which allows
  `drive-api.proton.me` and the block-storage hosts `fra-storage.proton.me` and `zrh-storage.proton.me`. The SDK has no login or
  session handling, so it is not used (spike #9).
  Proton plans a cryptography change for late 2026 / early 2027; the pinned CLI must be updated before then.
- **Google Drive:** Drive API v3 through Google's official Python client, scope `drive.file`, OAuth device flow,
  hosts `oauth2.googleapis.com` and `www.googleapis.com`.
- **Rejected:** rclone's `protondrive` backend, which is still beta and has reliability complaints ([forum][rclone-pd]);
  the Proton Drive desktop client syncing a host folder (needs a host mount and a sync client).

## Mailbox actions (constitution v1.0, P3 and P16)
Mail is no longer read-only. The assistant may change the mailbox in the ways its adapter declares as
`external_reversible` (ADR 0010). For IMAP (Proton Bridge first) the contract suite allows only:
- **Fetching without side effects:** `BODY.PEEK[]`, so fetching never sets `\Seen` by itself.
- **`SELECT`** of a swept mailbox or a declared target, only in a writing session (reading keeps `EXAMINE`).
- **`STORE`** of the declared flags (`\Seen` and declared keywords), as `±FLAGS.SILENT`.
- **`COPY` / `MOVE`** to declared targets. Proton labels appear as IMAP folders under `Labels/`, and copying a
  message there applies the label. Folders appear under `Folders/`, and `Archive` is a system folder (see
  "Proton Bridge over IMAP" below).
- **`CREATE`** of labels and folders under the declared prefixes.

Never `EXPUNGE`, `DELETE`, `RENAME`, `APPEND` or SMTP. If the server doesn't advertise `MOVE`, moves are turned
off rather than emulated with `EXPUNGE`. Implemented by change `mail-triage` (specs `mail/mailbox-actions`,
`mail/triage`); the guard is `WriteGuard` in `adapters/mail/imap.py`.

## Proton Bridge over IMAP (spike #7, 2026-12-04)
Read from the source of `ProtonMail/proton-bridge` and `ProtonMail/gluon` (main branch). Claims marked
*reported* still need a live check against a running Bridge (issue #41).
- **Listen address:** fixed at `127.0.0.1`. Only the port and SSL/STARTTLS can be changed (`change imap-port`,
  `imap-security` in `--cli`). Defaults: IMAP `1143` with STARTTLS.
- **Reaching it from the container:**
  - Podman with pasta (Linux default): `host.containers.internal` maps to the host's own address, not its
    loopback. `--network pasta:-T,1143` forwards the container's `127.0.0.1:1143` to the host's loopback.
    This is the recommended setup.
  - Docker Engine on Linux: `host-gateway` is the docker0 address, so use `--network host` or a `socat` relay.
  - Docker Desktop and Podman Desktop (Windows, macOS): `host.docker.internal` / `host.containers.internal`
    reach the host's localhost (Docker Desktop confirmed on Windows, spike #42).
  - `wslc` 3.0.5 (Windows): no host-gateway name, but the address that published connections arrive from
    (`169.254.73.254`) reaches services on Windows' loopback, with no admin rights or firewall prompt (spike #42,
    2026-12-07). The Bridge preset finds it from the user's own requests (CON-013).
  - Docker Engine or Podman inside WSL2 in NAT mode: Windows' loopback can't be reached; a relay is still open
    in #42.
  - Bridge in its own container next to autodo (a NAS, Compose): the mailbox is the Bridge service's name and
    the port its image forwards to `127.0.0.1:1143` (`bridge`, `143` with `excavador/proton-bridge`), checked on a
    Synology DS224+ (#265). `info` inside that container still shows `127.0.0.1:1143`. The Bridge preset
    tries `bridge`, `proton-bridge` and `protonmail-bridge` on 143 (CON-013).
- **Certificate:** self-signed, valid 20 years, issued for `127.0.0.1` only. Pin its fingerprint rather than
  checking the host name. `cert export` in `--cli` exports it. LOGIN is not refused before STARTTLS, so the
  client must insist on TLS itself.
- **Credentials:** the IMAP password is a per-account password that Bridge generates (`info` in `--cli`), not the
  Proton password. Combined mode has one login, split mode one per address.
- **Capabilities:** `IMAP4rev1 UNSELECT UIDPLUS MOVE ID IDLE STARTTLS AUTH=PLAIN`. No CONDSTORE/QRESYNC and no
  SPECIAL-USE capability, but `LIST` still returns `\Archive`, `\Sent`, `\Trash`, `\Junk`, `\Drafts`,
  `\All` and `\Flagged`. Find mailboxes by attribute: names come from the API and may be localised.
- **Mailboxes:** INBOX, Drafts, Sent, Starred, Archive, Spam, Trash, All Mail (visible by default) and
  Scheduled; `Folders` and `Labels` are `\Noselect`. All Mail holds every message again, so it is never swept.
- **Labels:** `COPY` to `Labels/X` adds the label and leaves the message where it was. `MOVE` from INBOX to a
  label behaves like COPY; `MOVE` out of a label removes the label; `MOVE` to a folder or system mailbox is
  exclusive. Prefer COPY for labels.
- **CREATE:** `Labels/X` creates a label (no nesting); `Folders/A/B` creates a folder whose parent must exist;
  top-level names are refused.
- **Never:** `\Deleted` + EXPUNGE removes a label in a label mailbox but **deletes permanently** in Trash or
  Drafts. Our contract never sends EXPUNGE anyway.
- **Flags:** `\Seen` syncs as read/unread; `\Flagged` is the Starred label.
- **UIDs:** gluon assigns them locally, and UIDVALIDITY is time-based, so a resync, repair, re-login or reinstall
  renumbers everything. Every message carries `X-Pm-Internal-Id`, Proton's own id, but autodo stays general
  IMAP (decided 2026-12-04) and keys on Message-ID instead, since Bridge offers no `OBJECTID`.
- **Headless:** `--cli` and `--noninteractive` exist; on Linux Bridge still needs `pass` or secret-service.

## Other mail providers (backlog, verify each before its adapter spec)
Proton through Bridge stays the default. Other providers are adapters behind `MailSource`, with the same declared
actions where the provider supports them:
- **Generic IMAP** (Fastmail, a hosting provider's mailbox, and so on): the same adapter and contract as Proton
  Bridge.
- **Gmail:** the `Gmail` preset (change `mail-source`) uses plain IMAP on `imap.gmail.com:993` with an app
  password, which needs 2-Step Verification; some Workspace domains turn app passwords off (verify). IMAP with
  OAuth needs the full-access `https://mail.google.com/` scope. The Gmail API's
  `gmail.modify` scope covers labels and read state without allowing permanent deletion, and `gmail.readonly`
  covers reading only. Prefer the API with the narrowest scope the declared actions need.
- **Microsoft 365 / Outlook.com:** IMAP OAuth (`IMAP.AccessAsUser.All`) is full access. Microsoft Graph has
  `Mail.Read` and `Mail.ReadWrite`, so prefer Graph with the narrowest scope.
- Each adapter declares its hosts, and keeps its tokens in the vault (ADR 0006).

## OCR (ADR 0015)
Everything runs locally, inside the container: **OCRmyPDF** with **Tesseract** and the `nld` and `eng` language
packs, from the image's Debian packages. It adds a text layer to scanned PDFs and leaves pages that already have
text alone. JPEG and PNG photos become a one-page PDF first; HEIC isn't supported yet. The OCRed PDF is kept next
to the original, which never changes. A vision model on a host runtime could become a second engine later.

Scanning hardware is up to the user. Anything that can write PDFs into `inbox/scans/` works: a scanner's
scan-to-folder (SMB share on the Windows host), or a phone-scan app that saves into a folder the Windows host
syncs. Avoid scan apps that upload to their own cloud first (P1).

## Exchange rates (ECB, change `fx-rates`)
- **Host:** `data-api.ecb.europa.eu`, HTTPS GET only, no key and no account. The adapter (`adapters/fx/ecb.py`) refuses
  any other host and any redirect away from it (P1).
- **Request:** `/service/data/EXR/D..EUR.SP00.A?startPeriod=<date>&format=csvdata&detail=dataonly`. The empty
  currency dimension asks for every currency, so a request reveals nothing about the instance's holdings (P2).
- **Data:** euro reference rates (`1 EUR = r X`) for about 30 currencies, one per TARGET working day, published at
  about 16:00 CET. The first fetch takes the whole history since 1999-01-04 (a few MB). Later fetches start 7 days
  before the latest stored date.
- **Opt-in:** off by default; switched on under Connections › Exchange rates.

## Release check (autodo.now, change `release-check`)
- **Host:** `autodo.now`, HTTPS GET only. The adapter (`adapters/net/release_feed.py`) refuses any other host
  and any redirect (P1).
- **Request:** `/releases.json`, the file the launcher reads too (WWW-005). No query string, no cookie, and the
  fixed `User-Agent: autodo` without a version, so the site learns nothing about the instance. 10 s timeout,
  at most 64 KiB.
- **When:** at start and daily while on, and on Check now under Settings › Name and home network › Updates.
- **Asked once:** the setup wizard's updates step (Keep on preselected). Nothing is sent before it is answered.

## Calendars (Phase 6)
| Calendar | Subscribe by URL | Import `.ics` | Write API | Fit |
|---|---|---|---|---|
| **Proton Calendar** | Yes, but fetched by Proton's servers, which can't reach a LAN-only feed | Yes | No public API or CalDAV (verify) | `.ics` file import |
| **Google Calendar** | Yes, fetched by Google's servers: same problem | Yes | Calendar API (verify scopes) | `.ics` import. API push only if P1 is changed to allow it. |
| **Apple Calendar, Thunderbird, DAVx⁵ on Android** | Yes, fetched by the device itself, so the LAN feed works while at home | Yes | CalDAV (needs a CalDAV server) | LAN feed |

## Accounting (file delivery to the administrator)
autodo never files anything. It hands the administrator a package of files. The first target is **Exact
Online**, which imports files. The package contains UBL invoices, CAMT.053 bank statements, and CSV/XLSX
registers with PDFs. Import formats (UBL version, CAMT or MT940, how ICP data is delivered) differ per
administrator, so they are settings, not constants. Twinfield is kept as a possible future
adapter ([Twinfield bank link][tw-bank], [Twinfield UBL][tw-ubl]).

## AI services (ADR 0020)
One model of the user's choice does every AI task. A service is added in Connections and lists its own models.
- **LM Studio and Ollama**, on this computer: found through the host gateway or on the LAN, tied to that machine.
  LM Studio's own list (`GET /api/v1/models`) says which models embed; its API tokens are optional.
- **OpenRouter**: sign-in with OAuth PKCE (S256), no app registration, a callback to autodo's own address on any
  port; it returns a user key. Its model list has prices.
- **Anthropic**: a key only. Anthropic does not let third-party apps offer sign-in with a Claude subscription, and
  its linked billing needs the developer's own back end, which P1 rules out. The model list
  (`GET /v1/models`) has no prices, so a shipped price list fills them in.
- **OpenAI**: a guided key, as for Anthropic; Sign in with ChatGPT is not offered (ADR 0020).
- **Laptops without a discrete GPU** can run small models (3 to 8B, Q4) through Vulkan or the CPU. Garbage output
  from 3B+ models on an Arrow Lake iGPU has been reported ([llama.cpp #19327][lcpp-bug]); the developer eval
  harness catches it. Batch jobs such as hourly mail triage don't need interactive speed.

[peaks-bv]: https://www.peaks.com/nl/en/blog/zakelijk-beleggen-bv/
[peaks-zak]: https://www.bank.nl/beleggingsrekening/brokers/peaks/peaks-zakelijke-beleggingsrekening/
[lcpp-bug]: https://github.com/ggml-org/llama.cpp/issues/19327

[eb-nl]: https://enablebanking.com/docs/markets/nl/
[eb-terms]: https://enablebanking.com/terms
[eb-linked]: https://enablebanking.com/docs/api/linked-accounts/
[eb-cl]: https://enablebanking.com/blog/2025/07/10/changelog-june-2025
[actual-eb]: https://actualbudget.org/docs/advanced/bank-sync/enable-banking
[asn-ais]: https://openbanking.asnbank.nl/build/image/pdf/api_psd2_ais_v1.25.pdf
[abn-dl]: https://www.abnamro.nl/en/personal/payments/credit-and-debit-transactions/download.html
[yuki-tri]: https://support.yuki.nl/en/support/solutions/articles/80000786202-triodos-bank-export-files
[inf-tri]: https://www.informer.nl/koppelingen/banken/triodos
[wise-pt]: https://docs.wise.com/api-docs/features/authentication-access/personal-tokens
[rev]: https://developer.revolut.com/docs/guides/manage-accounts/get-started/make-your-first-api-request
[t212]: https://docs.trading212.com/api.md
[t212-key]: https://helpcentre.trading212.com/hc/en-us/articles/14584770928157-Trading-212-API-key
[abp]: https://abp.nl/content/dam/abp/documenten/handleidingen-magazines/reading-guide-mijnabp.pdf
[mpo]: https://www.mijnpensioenoverzicht.nl/downloads-pensioenoverzicht
[bridge]: https://proton.me/support/bridge-for-linux
[mailpilot]: https://metal0.github.io/mailpilot/docs/email-providers/protonmail
[pd-cli]: https://proton.me/download/drive/cli/index.html
[pd-guide]: https://proton.me/blog/offsite-backup
[rclone-pd]: https://forum.rclone.org/t/proton-drive-unable-sync-copy-anything/52556
[tw-bank]: https://www.wolterskluwer.com/nl-nl/expert-insights/efficienter-boekhouden-met-een-bankkoppeling
[tw-ubl]: https://www.wolterskluwer.com/nl-nl/solutions/tax-accounting-software/content-suite/productblog/verstuur-facturen-in-ubl
