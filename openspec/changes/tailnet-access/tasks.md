## 1. Constitution and docs
- [ ] 1.1 P1 v1.15 in docs/constitution.md; docs/server/plan.md stage 2 row; docs/integrations.md Tailscale line
- [ ] 1.2 site/docs/nas.md "From anywhere" (#tailnet), getting-started.md pointer, calendar-feed.md port 8443

## 2. Backend
- [ ] 2.1 Setting `computer.tailnet` (WEB-006, SET-011), refused without a key, audited
- [ ] 2.2 Tailscale runs for the feed or the tailnet; serve 443 to the app (tailnet), Funnel 8443 to the listener (CAL-009, CAL-016)
- [ ] 2.3 Middleware lets Tailscale-held app clients in while on; proxy keeps refusing (CAL-014)
- [ ] 2.4 Origin and passkeys accept the tailnet name while on (WEB-006.d, USR-010.h)
- [ ] 2.5 Health check `tailnet` (WEB-007); Pause keeps Tailscale while on the tailnet (CAL-013)
- [ ] 2.6 Tests for every scenario listed in the proposal

## 3. Frontend
- [ ] 3.1 Settings switch with its help and address; Connections Tailscale group (Open from anywhere, Calendar feed, Tailscale key)
- [ ] 3.2 Gallery, docs/ui.md, main prototype (docs/design/prototype/)

## 4. Finish
- [ ] 4.1 Changelog fragment (heads-up: feed links change to :8443)
- [ ] 4.2 Full gate, archive, trace lock, PR
