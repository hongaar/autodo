## ADDED Requirements

### Requirement: ARC-031 Events from papers
`document.extract_fields` SHALL also return the events the paper names (0 to 3), with the same fields and confidence as MTR-031. Filing the paper SHALL request each as `event.create` following up the paper; one below the threshold SHALL be proposed (EVT-004). Its eval set SHALL gain at least 4 event cases, one with no event.

#### Scenario: ARC-031.a An appointment letter
- **GIVEN** a fake model that answers type `letter` with the event `Signing at the notary` on `2026-12-11` from `14:30` to `15:30` with confidence `0.9`
- **WHEN** the PDF is filed
- **THEN** the event SHALL be `planned` and follow up the paper

#### Scenario: ARC-031.b A paper with no event
- **GIVEN** a fake model that answers an invoice with no events
- **WHEN** the PDF is filed
- **THEN** no `event.create` SHALL be requested
