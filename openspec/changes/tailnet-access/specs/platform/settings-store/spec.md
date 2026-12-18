## MODIFIED Requirements

### Requirement: SET-011 Settings live in the store
The instance name, language, LAN access, tailnet access, host names, release check and channel, the AI settings (`ai.model`, `ai.embedding_model`, `ai.hide_names`, `ai.threshold`, `ai.thinking`, `ai.monthly_limit`, `ai.currency`), the
counters of AUT-006 and AUT-007, the mail check interval, the file inbox's default area, the exchange rates switch
and the theme SHALL be settings in the store, and every part of autodo SHALL read them from it.

#### Scenario: SET-011.a A setting takes effect
- **WHEN** a user turns LAN access on through `PUT /api/settings/computer.lan`
- **THEN** This installation SHALL show it on, the next request from `192.168.1.20` SHALL be handled (CTR-005), and
  the audit log SHALL hold one entry
