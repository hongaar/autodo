# Design: live updates

## Notice board (core)
`autodo.core.notices` holds a small in-process publish/subscribe board: `announce(topics, source_tab=None)` and
`listen(tab)`, an async iterator of topic sets. It is pure Python with no integration code, so core stays free of
adapters (P6). One board per instance, held by the instance; services announce through it.

## Who announces
- Health (`HealthService` run in the web layer): after a run, if the set of failing checks or their texts differ
  from the last report, announce `today`, `office`, `counts`.
- Jobs: the job runner announces after every finished run (ok or failed): `today`, `counts` plus the job's own
  topic (mail sync → `mail`, paper inbox → `papers`, bank import → `money`, calendar → `calendar`).
- API writes: a middleware announces after every successful `POST`/`PUT`/`PATCH`/`DELETE` under `/api/`: the
  route's first path segment as topic (`/api/mail/...` → `mail`, `/api/shell/...` → all, `/api/settings` →
  `settings`), plus `today` and `counts`. The app sends its tab id in the `X-Autodo-Tab` header; that tab's
  stream skips the echo.
- Lease reader: when `SharingService` takes in a newer generation, it announces all topics.

## The stream
`GET /api/events?tab=<id>` is an async endpoint (no thread per open tab), behind the session. It sends
`event: stale` / `data: {"topics": [...]}`, a comment line as keep-alive every 15 s, and ends when the session
logs out or the vault locks. Announcements that arrive within 250 ms are merged into one event.

## The app
The shell opens one `EventSource` after login and shares it through context. `useAnswer(load, deps, {topics})`
refetches quietly when one of its topics is announced: it keeps the old data on screen and does not set
`loading`. On `open` after an error (a reconnect) every mounted `useAnswer` with topics refetches once. Mocked
runs (`mocked()`) and browsers without `EventSource` keep today's behaviour.

## Data leaving the machine
None.
