## MODIFIED Requirements

### Requirement: CON-023 Bank connections in Connections
Connections SHALL have a Bank group listing each bank connection (SEB-002, SRB-001, ST2-001) with its accounts, their areas, its last fetch and, for Enable Banking, when its permission ends; and each account read only from statement files, with its latest statement's date. A connection SHALL offer Fetch now, Change and Remove.

#### Scenario: CON-023.a The Bank group
- **GIVEN** an Enable Banking connection `Fakebank` with two accounts fetched today at `03:10`, a Revolut Business connection, and an account read only from a statement of `2026-12-08`
- **WHEN** a user opens Connections
- **THEN** the Bank group SHALL list both connections with their accounts, areas and last fetch, `Fakebank`'s permission end, and the statement-file account with `8 December`

#### Scenario: CON-023.b The hosts are declared
- **WHEN** the connections are listed with an Enable Banking, a Revolut Business and a Trading 212 connection
- **THEN** they SHALL name `api.enablebanking.com`, `b2b.revolut.com` and `live.trading212.com`, and a request from any of them to another host SHALL be refused (CON-002)

### Requirement: CON-025 Choosing a bank
`Connect a bank` SHALL open one list of banks and brokers with a find field: Enable Banking's banks (SEB-002), Revolut Business (SRB-001) and Trading 212 (ST2-001) alike, without naming the service behind them, and for a bank not listed, how to give statement files. Choosing a bank SHALL go straight to signing in there, or to its key, with the Enable Banking setup (SEB-001) only the first time.

#### Scenario: CON-025.a One list of banks
- **GIVEN** a fake Enable Banking offering `Fakebank` and `Testbank` in `NL`
- **WHEN** a user opens Connect a bank
- **THEN** the list SHALL hold `Fakebank`, `Revolut Business`, `Testbank` and `Trading 212` in one list, and no row SHALL name Enable Banking

## ADDED Requirements

### Requirement: CON-026 Changing a key
`Change the key` on a connection with a key (SRB-001, ST2-001) SHALL check the new key like the first one and put it in the place of the old one, keeping the connection, its accounts and their areas. A key of another account SHALL be refused, and the old key SHALL stay.

#### Scenario: CON-026.a A new key
- **GIVEN** a Revolut Business and a Trading 212 connection, each with an area picked, whose keys are refused since today
- **WHEN** a user gives each connection a new key of the same account, and then a Trading 212 key of another account
- **THEN** there SHALL still be two connections with the same accounts and areas, the next fetch SHALL work with the new keys, and the last key SHALL be refused as belonging to another account
