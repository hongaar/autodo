## MODIFIED Requirements

### Requirement: LED-019 In and out
The Money API SHALL list the transactions of the areas in view, newest first, 50 at a time, each with its counterparty, date, amount, area, state, the title of the document it is matched to if any, the documents proposed for it (REC-005) with their link, title, date, amount and area, and whether it has a card on Today.

#### Scenario: LED-019.a The newest first
- **GIVEN** 60 transactions in `Household`, the newest one matched to `Eneco, bill for November`
- **WHEN** the Money API lists them
- **THEN** it SHALL return the 50 newest, the first with the title `Eneco, bill for November`, and a way to get the next 10

#### Scenario: LED-019.b A proposed paper comes with the row
- **GIVEN** a transaction of `-86.40` `EUR` with one proposed `pays` link to `Linde, invoice 3391`, and one with two proposed links
- **WHEN** the Money API lists them
- **THEN** the first SHALL carry that invoice with its link, and the second both documents

### Requirement: LED-020 A payment, opened
The Money API SHALL return for one transaction: its amount, state, what the bank says (its description, counterparty and booking date as imported, LED-011), the documents it pays with the reason of the match, the documents proposed for it, and where it was put: its area and the folder of the matched document. When it pays no document yet, it SHALL also return the papers it may be linked to (LED-026).

#### Scenario: LED-020.a Opened
- **GIVEN** a transaction of `€ 142,10` with the description `Direct debit, customer 55 20 183`, matched by the unique matcher to `Eneco, bill for November` in `Bills/Energy`
- **WHEN** a user opens it
- **THEN** the answer SHALL hold the amount, `matched`, the description, the document with the matcher's reason, and `Household`, `Bills/Energy`

### Requirement: LED-023 A payment's sheet
An opened payment SHALL show, in this order: its amount and state; In short, why; the question cards on Today about it, answered right there through Today, except a proposed `pays` link; `Could it be?`, its proposed papers (LED-025); what the bank says; Related, the papers it pays; `Link a paper` when it pays none (LED-026); and where it was put.

#### Scenario: LED-023.a A payment's question comes with it
- **GIVEN** the synthetic world, with a payment that a question on Today asks about
- **WHEN** a user opens that payment and a matched payment through the API
- **THEN** the first answer SHALL hold the question's card with its answers, and the second SHALL hold none

#### Scenario: LED-023.b The question answered on the payment
- **GIVEN** a payment of `€ 240,00` to `Bakker Dakwerken` with the question `Home or business?`
- **WHEN** a user opens it in Money and presses `Business`
- **THEN** the question SHALL be answered with a way to undo it, and the payment SHALL show what the bank says and the papers it pays

## REMOVED Requirements

### Requirement: LED-021 Money only looks
**Reason**: Money now confirms, turns down and links papers to payments, which changes autodo's own bookkeeping.
**Migration**: LED-024 keeps the promise that matters: Money never reaches a bank and never pays or moves money.

## ADDED Requirements

### Requirement: LED-024 Money never pays
No call made from the Money screen SHALL reach a bank or an account. The Money API SHALL change nothing but which documents a transaction pays (LED-025, LED-026). The screen SHALL say under the accounts that autodo can only look and cannot pay or move money.

#### Scenario: LED-024.a Only links change
- **WHEN** the contract of the Money screen is checked
- **THEN** every endpoint that is not a `GET` SHALL be one of confirm, not this, undo and link a paper, and the screen SHALL show the sentence that autodo cannot pay or move money

### Requirement: LED-025 Confirm and Not this
A user SHALL be able to confirm a proposed `pays` link of a payment, or turn it down with `Not this`, on the payment's row in In and out when it has exactly one proposed paper, and in its sheet. Confirm SHALL make the link confirmed with the user as actor (LNK-003); Not this SHALL dismiss it (REC-003). Either SHALL show what was done with `Undo`, which SHALL bring the proposal back. A row with two or more proposed papers SHALL say how many could fit and offer no buttons.

#### Scenario: LED-025.a Confirm on the row
- **GIVEN** a payment of `€ 86,40` to `Tandartspraktijk Linde` with one proposed paper `Linde, invoice 3391`
- **WHEN** a user opens Money and presses `Confirm` on its row
- **THEN** the payment SHALL be `matched` to that invoice, the invoice SHALL be `paid`, and the row SHALL offer `Undo`

#### Scenario: LED-025.b Not this in the sheet
- **GIVEN** a payment of `€ 45,00` with two proposed papers
- **WHEN** a user opens it and presses `Not this` on the first
- **THEN** that pair SHALL be dismissed and not proposed again, and the sheet SHALL still offer the second

#### Scenario: LED-025.c Undo
- **GIVEN** a payment whose proposed paper a user confirmed, and one whose proposed paper a user turned down
- **WHEN** the user presses `Undo` on each
- **THEN** both papers SHALL be proposed again

### Requirement: LED-026 Link a paper
A payment that pays no document SHALL offer `Link a paper`: the invoices and receipts in its currency that are not `paid`, in any area, not already linked to it, with the same amount first and then by the days between their date and the booking date, at most 20, narrowed by a part of their title. Picking one SHALL link it as REC-009 says, with `Undo`.

#### Scenario: LED-026.a Likely papers first
- **GIVEN** a payment of `-349.00` `EUR` in `Business`, an open invoice of `349.00` `EUR` in `Business`, an open receipt of `47.95` `EUR` in `Household`, a paid invoice of `349.00` `EUR`, and an invoice of `349.00` `USD`
- **WHEN** a user opens the payment, and then narrows by `receipt`
- **THEN** the papers SHALL be the open invoice and then the receipt, and after narrowing only the receipt

#### Scenario: LED-026.b Linked with Undo
- **GIVEN** a payment that pays no document and an open invoice of the same amount
- **WHEN** a user picks the invoice under `Link a paper`, and then presses `Undo`
- **THEN** the payment SHALL first be `matched` to it with the user as actor, and then pay nothing again
