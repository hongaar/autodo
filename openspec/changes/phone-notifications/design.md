# Design

## D1 A key for one question, not a session
A web session lives 7 days at most and can do everything. The phone gets a random 256-bit key instead, accepted by
`GET /api/phones/news` only. autodo stores its SHA-256, the user, the phone's name and the day, in the encrypted database. The
app keeps the key in its private storage, which is not backed up. All network gates (LAN, tailnet) still apply.

## D2 Locked means it can't check the key
While the vault is locked the database is closed, so no key can be checked. autodo then answers "locked" to any caller
that already passes the network gates. That tells such a caller only that the instance is locked. The alternative, a copy of the key
hashes outside the vault, would store data outside encryption to hide very little.

## D3 A number and marks
A number alone misses "one done, one new". So the answer has one mark per waiting card: a keyed hash of the card's id,
keyed by the phone's own key hash. The phone notifies when a mark it hasn't had appears, and can learn nothing from the marks. What
waits is Today for every area (`TodayService.cards`), with the latest health report, not a fresh one.

## D4 "Last asked" stays in memory
Writing a time every 15 minutes would change the shared data, and with cloud storage upload a new generation each time.
The time is kept in memory, so after a restart a phone reads "hasn't asked since I restarted".

## D5 The app
WorkManager runs the check with a network constraint. `core` decides what to show from the previous and the new
answer; `app` only fetches and notifies. The same certificate rule applies as for the pages (APP-001). No answer
shows nothing, because a phone away from the tailnet is normal; This phone says when autodo last answered. An answer `401` means the phone was
removed: the app forgets the key and turns the switch off.

The first question after a login is Android's own permission question, so there is no extra screen. Android 10 to 12
have no such question; there the user turns notifications on in This phone.

## D6 Removing is not locking out
A lost phone may still have a session and a passkey. The Remove sheet says so and points to the passkeys above it.

## Data leaving the machine
Only the answer in D3, to the household's own phone, over HTTPS. Ports and adapters: the web adapter and a phones store in the
SQLite adapter; no integration-specific code in core.
