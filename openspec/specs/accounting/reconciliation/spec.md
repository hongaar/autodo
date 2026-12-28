# accounting/reconciliation Specification

## Purpose

Invoices and receipts matched to the bank transactions that pay them, through `pays` links (ADR 0011): exact
amounts in integer minor units (P10), candidates within one scope (P11), a matcher that confirms only pairs
that are unique on both ends and agree on the counterparty's name, and everything else proposed for a user.
Every run is an undoable action (P16). Payment status follows the confirmed links. Matching moves no money (P3)
and calls no model.

## Requirements

### Requirement: REC-001 The pays link
The `reconciliation` module SHALL be declared, with the link type `pays` from a `transaction` to a `document`. A `pays` link SHALL be refused when the document is not an `invoice` or a `receipt`, or when its currency is not the transaction's currency. A transaction MAY pay several documents, and a document MAY be paid by several transactions. Linking moves no money (P3).

#### Scenario: REC-001.a Only invoices and receipts in the same currency are paid
- **GIVEN** a transaction of `-123.45` `EUR`, a letter, and an invoice of `123.45` `USD`
- **WHEN** a `pays` link is created from the transaction to the letter, and from the transaction to the invoice
- **THEN** both SHALL be refused with a reason, and no link SHALL exist

### Requirement: REC-002 Candidates
A transaction and a document SHALL be candidates for each other when they are in the same scope, the document is an `invoice` or `receipt` with an amount and a date that is not marked `needs review`, the currencies are the same, the transaction's amount without its sign equals the document's amount in minor units, and the transaction was booked from 30 days before to 120 days after the document's date. Debits and credits SHALL both be candidates.

#### Scenario: REC-002.a An exact amount in the window is a candidate
- **GIVEN** an invoice of `Example Plumbing` for `123.45` `EUR` dated `2027-01-20` in `Household`
- **WHEN** a transaction of `-123.45` `EUR` booked `2027-02-03`, and one of `123.45` `EUR` booked `2027-01-25`, are imported into `Household`
- **THEN** each transaction SHALL get a `pays` link to the invoice

#### Scenario: REC-002.b Near misses are not candidates
- **GIVEN** an invoice of `123.45` `EUR` dated `2027-01-20` in `Household`
- **WHEN** transactions of `-123.44` `EUR` on `2027-02-03`, `-123.45` `USD` on `2027-02-03`, `-123.45` `EUR` on `2027-05-21`, and `-123.45` `EUR` on `2027-02-03` in `Example BV` are imported
- **THEN** none of them SHALL get a `pays` link

### Requirement: REC-003 Paid and dismissed pairs are not candidates
A transaction or document that already has a confirmed `pays` link SHALL NOT be a candidate. A user SHALL be able to dismiss a proposed link, on Money or by answering no on Today's card about it, which SHALL remove it and be recorded with the user as actor; a dismissed pair SHALL NOT be a candidate again.

#### Scenario: REC-003.a A paid invoice is not proposed again
- **GIVEN** an invoice of `50.00` `EUR` with a confirmed `pays` link from a transaction
- **WHEN** another transaction of `-50.00` `EUR` in the window is imported
- **THEN** it SHALL get no `pays` link to that invoice

#### Scenario: REC-003.b No on Today dismisses
- **GIVEN** a transaction with a proposed `pays` link, shown as a card on Today
- **WHEN** a user answers no on that card
- **THEN** the link SHALL no longer exist, the pair SHALL be recorded as dismissed by the user, and a new match run SHALL not propose it again

### Requirement: REC-004 The reconciliation.match tool
The tool `reconciliation.match` (effect `internal`, default `act_with_undo`) SHALL create one `pays` link, as the assistant, for each candidate pair. The assistant SHALL request it after a ledger import that added transactions and after filing an invoice or receipt. A user SHALL be able to request it for a scope. A run without candidates SHALL record no action. Undoing a run SHALL remove its links.

#### Scenario: REC-004.a Filing an invoice finds an earlier transaction
- **GIVEN** a debit of `-123.45` `EUR` to `Example Plumbing` booked `2027-02-03` in `Household`
- **WHEN** an invoice of `Example Plumbing` for `123.45` `EUR` dated `2027-01-20` is filed in `Household`
- **THEN** the transaction SHALL have a `pays` link to the invoice, and the action log SHALL hold one `reconciliation.match` action of the assistant

#### Scenario: REC-004.b No candidates, no action
- **WHEN** a statement whose transactions have no candidate is imported
- **THEN** the action log SHALL hold no `reconciliation.match` action

#### Scenario: REC-004.c Undoing a run
- **GIVEN** a `reconciliation.match` action that confirmed a `pays` link
- **WHEN** a user undoes it
- **THEN** the link SHALL no longer exist, and the invoice SHALL be `open`

### Requirement: REC-005 The reconciliation.unique matcher
The matcher `reconciliation.unique` SHALL confirm a `pays` link when the pair is the only candidate of both its ends and the counterparty names agree. Names SHALL agree when, ignoring case, accents, spaces, dashes and other punctuation, and legal-form words such as `B.V.` or `GmbH`, they are equal or differ in one letter (one added, dropped or replaced), as small OCR mistakes do. Word order SHALL matter. Every other link that a run creates SHALL stay `proposed`.

#### Scenario: REC-005.a A unique match with the same counterparty is confirmed
- **GIVEN** an invoice of `Example Plumbing` for `123.45` `EUR` dated `2027-01-20` in `Household`
- **WHEN** a statement with a debit of `-123.45` `EUR` to `EXAMPLE PLUMBING B.V.` booked `2027-02-03` is imported into `Household`
- **THEN** the transaction SHALL have a confirmed `pays` link to the invoice with the matcher `reconciliation.unique`

#### Scenario: REC-005.b An ambiguous match stays proposed
- **GIVEN** two invoices of `Example Plumbing` for `50.00` `EUR` dated `2027-01-10` and `2027-01-20`
- **WHEN** one debit of `-50.00` `EUR` to `Example Plumbing` booked `2027-01-25` is imported
- **THEN** the transaction SHALL have two `proposed` `pays` links, one to each invoice

#### Scenario: REC-005.c Another counterparty stays proposed
- **GIVEN** an invoice of `Example Plumbing` for `123.45` `EUR` dated `2027-01-20`
- **WHEN** a debit of `-123.45` `EUR` to `Example Grocer` booked `2027-02-03` is imported
- **THEN** the transaction SHALL have one `proposed` `pays` link to the invoice

#### Scenario: REC-005.d Spaces, dashes and one letter don't matter
- **GIVEN** an invoice of `Examp1e Plumbing` for `75.00` `EUR` dated `2027-03-01`, as read by OCR
- **WHEN** a debit of `-75.00` `EUR` to `EXAMPLE-PLUMBING B.V.` booked `2027-03-10` is imported
- **THEN** the transaction SHALL have a confirmed `pays` link to the invoice

#### Scenario: REC-005.e Word order and bigger differences stay proposed
- **GIVEN** invoices of `Plumbing Example` for `75.00` `EUR` and `Exmple Plumbng` for `60.00` `EUR`, both dated `2027-03-01`
- **WHEN** debits of `-75.00` `EUR` and `-60.00` `EUR` to `Example Plumbing` booked `2027-03-10` are imported
- **THEN** each transaction SHALL have one `proposed` `pays` link to the invoice of its amount

### Requirement: REC-006 Payment status
An invoice or receipt with an amount SHALL be `open` when no live transaction has a confirmed `pays` link to it, `partly paid` when the sum of those transactions' amounts without their signs is less than its amount, and `paid` otherwise, computed in integer minor units. A transaction that was removed, for example by undoing its import (LED-014), SHALL NOT count.

#### Scenario: REC-006.a Paid in two parts
- **GIVEN** an invoice of `100.00` `EUR`
- **WHEN** a transaction of `-40.00` `EUR` is linked `pays` to it, and then one of `-60.00` `EUR`
- **THEN** the invoice SHALL first be `partly paid` and then `paid`

#### Scenario: REC-006.b Undoing an import reopens the invoice
- **GIVEN** an invoice paid by a transaction through a confirmed `pays` link
- **WHEN** a user undoes the import of that transaction
- **THEN** the invoice SHALL be `open`

#### Scenario: REC-006.c The status follows the sum
- **WHEN** any invoice amount and any list of confirmed paying amounts in its currency are given (property-based)
- **THEN** the status SHALL be `open` for an empty list, `partly paid` when the sum of the absolute amounts is below the invoice amount, and `paid` otherwise

### Requirement: REC-009 Linking by hand
A user SHALL be able to link a transaction `pays` to an invoice or receipt in the same currency that is not `paid`, in any scope. The link SHALL be confirmed, with the user as actor.

#### Scenario: REC-009.a Linking by hand across scopes
- **GIVEN** a transaction of `-80.00` `EUR` in `Household` and an `open` invoice of `80.00` `EUR` in `Example BV`
- **WHEN** `alex` links the transaction to the invoice
- **THEN** a confirmed `pays` link SHALL exist with actor `user:alex`, the transaction SHALL stay in `Household`, and the invoice SHALL be `paid`

### Requirement: REC-010 No papers for savings and investments
A transaction on a savings or investment account (LED-033) SHALL NOT be a candidate for a document.

#### Scenario: REC-010.a Interest that equals a bill
- **GIVEN** an invoice of `24.80` `EUR` in `Household` and interest of `24.80` `EUR` on a savings account there, within the window of REC-002
- **WHEN** the interest is imported
- **THEN** no `pays` link SHALL be made
