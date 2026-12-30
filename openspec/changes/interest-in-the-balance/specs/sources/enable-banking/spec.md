## ADDED Requirements

### Requirement: SEB-011 Banks that can add interest to the balance
The Enable Banking adapter SHALL know which banks can add interest to the balance without a transaction, and say so of their accounts, so that Today asks about it (LED-041): `Wise`. About an account at any other bank Today SHALL NOT ask.

#### Scenario: SEB-011.a Wise and another bank
- **GIVEN** a fake Enable Banking with an account at `Wise` and one at `Fakebank`, each fetched once with `1000.00` `EUR`
- **WHEN** the next day both have no transactions and a booked balance of `1000.35` `EUR`
- **THEN** both SHALL have a difference of `0.35` `EUR` and no interest yet, and Today SHALL ask about the account at `Wise` only
