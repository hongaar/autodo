# Design: Mail

## Context

Mail is placed and triaged by `mail-sweep` (MTR-001) and followed up by todos (MTR-010). The base
(`redesign-base`) gives the screen folder `mail`, `api/contracts/mail.py`, `?area=` and the kit. Today
(`redesign-today`) decides what is a card; Find (`redesign-find-or-ask`) gives the scoped find field.

## Decisions

**D1. The gist is part of `mail.triage`'s answer**, not a new workload: the model already reads the mail to
triage it, so one more field costs no extra call and sends nothing new. The eval set gains a check that the
gist is present and at most 160 characters; its content is not scored.

**D2. Folders are computed, not stored**, from the category, the cards of the Today service and one stored
flag, "put away by the user". Computing keeps Mail true when a card is done on Today, without a second write.

**D3. Putting away is local.** The mailbox already got its labels, read mark and move from MTR-006. A
second write for "read" would be a new effect for no gain; the flag is enough.

**D4. Noise is a count over 7 days**, linking to the receipt filtered on Mail, where the grouped line of
ACT-010 lists them.

**D5. The reply** is `mailto:<sender>?subject=Re: <subject>`; no body, so no text leaves through a URL.

## Risks / Trade-offs

- [A triage answer without a gist] → the subject stands in (MTR-020.b).
- [A mail with several todos, some done] → it stays in `needs_you` while any is open.
- [Today's cards are built in parallel] → Mail counts as a card an open todo that follows the mail up, or
  a mail that needs review (MTR-004); joining with Today's card service is wave 2.
