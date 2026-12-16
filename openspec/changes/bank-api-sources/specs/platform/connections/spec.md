## ADDED Requirements

### Requirement: CON-023 Bank connections in Connections
Connections SHALL have a Bank group listing each bank connection (SEB-002, SRB-001) with its accounts, their areas, its last fetch and, for Enable Banking, when its permission ends; and each account read only from statement files, with its latest statement's date. A connection SHALL offer Fetch now, Change and Remove.

#### Scenario: CON-023.a The Bank group
- **GIVEN** an Enable Banking connection `Fakebank` with two accounts fetched today at `03:10`, a Revolut Business connection, and an account read only from a statement of `2026-12-08`
- **WHEN** a user opens Connections
- **THEN** the Bank group SHALL list both connections with their accounts, areas and last fetch, `Fakebank`'s permission end, and the statement-file account with `8 December`

#### Scenario: CON-023.b The hosts are declared
- **WHEN** the connections are listed with an Enable Banking and a Revolut Business connection
- **THEN** they SHALL name `api.enablebanking.com` and `b2b.revolut.com`, and a request from either to another host SHALL be refused (CON-002)

### Requirement: CON-024 A bank connection that needs you
A bank connection SHALL say `Needs you` with the reason when its last fetch failed or was refused (LED-029), or its permission ends within 14 days or has ended (SEB-005).

#### Scenario: CON-024.a A fetch that was refused
- **GIVEN** a connection whose last fetch was refused because the balance did not add up
- **WHEN** a user opens Connections
- **THEN** its row SHALL say `Needs you` with that reason

### Requirement: CON-025 Choosing a bank
`Connect a bank` SHALL open one list of banks with a find field: Enable Banking's banks (SEB-002) and Revolut Business (SRB-001) alike, without naming the service behind them, and for a bank not listed, how to give statement files. Choosing a bank SHALL go straight to signing in there, or to its key, with the Enable Banking setup (SEB-001) only the first time.

#### Scenario: CON-025.a One list of banks
- **GIVEN** a fake Enable Banking offering `Fakebank` and `Testbank` in `NL`
- **WHEN** a user opens Connect a bank
- **THEN** the list SHALL hold `Fakebank`, `Revolut Business` and `Testbank` in one list, and no row SHALL name Enable Banking
