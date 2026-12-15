## 1. Backend
- [ ] 1.1 Tests API-008.a–d: stream needs the session, sends stale topics, keep-alive, ends on logout
- [ ] 1.2 Notice board in core and the `/api/events` endpoint
- [ ] 1.3 Tests API-009.a–d: health change, finished job, API write (no echo to its own tab), reader takes a newer copy
- [ ] 1.4 Announce from health, the job runner, the write middleware and the lease reader

## 2. App
- [ ] 2.1 UI tests UIX-032.a–c: a new todo appears on Today in place, an open sheet stays, reconnect refetches
- [ ] 2.2 Shell event stream, `useAnswer` topics and quiet refetch, topics on every screen's loads
- [ ] 2.3 `docs/ui.md` note on live updates

## 3. Finish
- [ ] 3.1 Run `uv run python -m tools.gate`, and every gate must pass
