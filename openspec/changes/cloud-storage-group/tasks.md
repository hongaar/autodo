## 1. Several services
- [ ] 1.1 `instance.json` keeps the connected services with their accounts and the backup target; credentials sealed per driver (STO-019)
- [ ] 1.2 Connect a second driver, refuse the same driver twice, disconnect one, change the backup target (STO-019.a, STO-019.b, STO-018.b, STO-018.d)
- [ ] 1.3 Finish a sign-in in the background (STO-020.a)

## 2. API and screen
- [ ] 2.1 `GET/POST /office/connections/storage` carry the services and the backup target; disconnect and backup-target endpoints
- [ ] 2.2 Connections: Cloud storage group, `Add cloud storage`, the service's `Change` sheet with `Disconnect`, the backup row with `Change` (STO-004.b, STO-018.a, STO-018.c, CFG-011.c)
- [ ] 2.3 Gallery and `docs/ui.md` where the rows changed

## 3. Finish
- [ ] 3.1 Full gate, archive, changelog fragment
