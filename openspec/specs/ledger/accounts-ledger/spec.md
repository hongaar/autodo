# ledger/accounts-ledger Specification

## Purpose

Bank accounts per scope (constitution P11) and their transactions, imported from statement files: amounts
in integer minor units with an ISO 4217 currency (P10), never duplicated on re-import and each traceable to
its file (P4), with statements that must add up. Every import, by upload or from mail, runs through one tool
that can be undone; the files themselves are kept (P13). The ledger moves no money (P3).

## Requirements

### Requirement: LED-008 Bank accounts belong to a scope
A bank account SHALL be identified by its IBAN, or without one by the reference its bank gives it, and its currency, and SHALL belong to exactly one scope (P11). The `ledger` module SHALL be declared. The first import of a statement for a new account SHALL place the account in the scope the user chose for that import. Every later import for that account SHALL use the account's scope, whatever scope is chosen. Every transaction SHALL be an item of kind `transaction` in its account's scope.

#### Scenario: LED-008.a The first import of an account places it in the chosen scope
- **GIVEN** no account for `NL91ABNA0417164300` `EUR`
- **WHEN** `alex` imports a statement for that account and chooses the scope `Example BV`
- **THEN** the account SHALL belong to `Example BV`, and each imported transaction SHALL be an item of kind `transaction` in `Example BV`

#### Scenario: LED-008.b Later imports follow the account's scope
- **GIVEN** the account `NL91ABNA0417164300` `EUR` in `Example BV`
- **WHEN** a later statement for it is imported with the scope `Household` chosen
- **THEN** its new transactions SHALL be in `Example BV`, and the import result SHALL say they went to `Example BV`

#### Scenario: LED-008.c An account without an IBAN
- **GIVEN** a bank that gives a `USD` account and a `GBP` account without an IBAN, each with its own reference
- **WHEN** both are fetched twice
- **THEN** the ledger SHALL hold two accounts, each with its own transactions, none of them twice

### Requirement: LED-009 Amounts in integer minor units
A transaction's amount SHALL be stored as a signed integer number of minor units with an ISO 4217 currency code: positive for a credit, negative for a debit (P10). Amounts SHALL be read from decimal text without floats, using the number of decimals of the currency (two for `EUR`, zero for `JPY`, three for `KWD`). An amount with more decimals than its currency allows, or with a currency code that is not in ISO 4217, SHALL be refused.

#### Scenario: LED-009.a Debits and credits in minor units
- **WHEN** a statement holds a debit of `123.45` `EUR` and a credit of `0.10` `EUR`
- **THEN** the transactions SHALL hold `-12345` and `10`, both `EUR`

#### Scenario: LED-009.b Decimals follow the currency
- **WHEN** amounts `1500` `JPY`, `1.234` `KWD` and `1.234` `EUR` are read
- **THEN** the first two SHALL become `1500` and `1234` minor units, and `1.234` `EUR` SHALL be refused as having too many decimals

#### Scenario: LED-009.c Decimal text and minor units round-trip
- **WHEN** any integer number of minor units in any supported currency is written as decimal text and read back (property-based)
- **THEN** the result SHALL equal the original number, and no float SHALL be involved

### Requirement: LED-010 Idempotent import
Importing a statement file SHALL store the file as a raw object (ING-009) and record an import batch with its source, adapter version, user and instance. An entry SHALL be identified by the bank's entry reference when given, else by a deterministic fingerprint that counts identical entries on one day in one file apart. An entry already in the ledger SHALL NOT be added again (P4). The import result SHALL count the new and the already known transactions.

#### Scenario: LED-010.a The same file twice
- **GIVEN** a statement file with 5 entries, imported once
- **WHEN** the same file is imported again
- **THEN** the result SHALL say 0 new and 5 already known, the account SHALL still have 5 transactions, and the store SHALL hold one raw object for the file

#### Scenario: LED-010.b Overlapping statements
- **GIVEN** a statement for January 1 to 31 with 5 entries, imported
- **WHEN** a statement for January 15 to February 15 is imported that repeats 2 of those entries and adds 3 others
- **THEN** the result SHALL say 3 new and 2 already known, and the account SHALL have 8 transactions

#### Scenario: LED-010.c Two identical payments on one day
- **GIVEN** a statement without entry references that holds two debits of `4.50` `EUR` to the same counterparty with the same description on the same day
- **WHEN** it is imported, and then imported again
- **THEN** the account SHALL have 2 such transactions after both imports

### Requirement: LED-011 Every transaction traces back to its file
Each transaction SHALL keep its statement, the position of its entry in the file, its import batch, the adapter and its version, and the raw object of the file (P4). A transaction's trace SHALL return these, and the original file.

#### Scenario: LED-011.a From a transaction to its file
- **GIVEN** a transaction imported from the third entry of `statement-2027-01.xml` by `alex`
- **WHEN** the transaction's trace is read
- **THEN** it SHALL hold the file name, the statement id, entry position 3, the import time, `alex`, the adapter name and version, and the file SHALL read back as exactly the uploaded bytes

### Requirement: LED-012 Statement balances must add up
For each statement the opening booked balance plus the sum of its booked entries SHALL equal the closing booked balance, in minor units. A file with a statement that does not add up SHALL be refused as a whole, naming the statement and the difference, and nothing from it SHALL be added to the ledger. The closing balance of the latest statement SHALL be the account's balance, with its date.

#### Scenario: LED-012.a Balances that add up
- **GIVEN** a statement with opening balance `1000.00` `EUR`, entries `-123.45` and `50.00`, and closing balance `926.55` `EUR`
- **WHEN** it is imported
- **THEN** the import SHALL succeed and the account SHALL show balance `926.55` `EUR` on the statement's closing date

#### Scenario: LED-012.b Balances that don't add up
- **GIVEN** the same statement with closing balance `926.50` `EUR`
- **WHEN** it is imported
- **THEN** the import SHALL be refused with a message naming the statement and a difference of `0.05` `EUR`, and no account, transaction or import batch SHALL be added

### Requirement: LED-014 The ledger.import_statement tool
The `ledger` module SHALL declare the tool `ledger.import_statement` with effect class `internal` and default level `act_with_undo`, and every import SHALL run through it: an upload as an action of the user, a mail attachment (MTR-014) as an action of the assistant, shown on the mail and keeping the mail as its source. Its inverse SHALL remove what the import added, except transactions another kind of source holds (LED-028) and an account still in use; the raw file SHALL stay (P13).

#### Scenario: LED-014.a Undoing an import
- **GIVEN** a statement file with 3 new entries imported by `ledger.import_statement`, for an account that existed before
- **WHEN** a user undoes the action, and then imports the file again
- **THEN** after the undo the account SHALL have none of those 3 transactions and the raw object SHALL still exist, and after the new import it SHALL have all 3

#### Scenario: LED-014.b A statement from mail traces back to the mail
- **GIVEN** a statement imported from an attachment of the mail `Your statement` in `Household`
- **WHEN** one of its transactions' trace is read
- **THEN** its trace SHALL name the mail, and the action log SHALL hold the import as an action of the assistant

### Requirement: LED-015 Statement files in every supported format
The ledger SHALL take statement files in each format a statement source reads (CAMT.053, SCM-001; MT940, SMT-001), by the file inbox and by mail. It SHALL recognise a file's format by its content, not its name, and read it with that format's source. The import batch and each transaction's trace SHALL name that source and its version (LED-010, LED-011). A file in no supported format SHALL be refused with a reason that names the supported formats, and nothing from it SHALL be added.

#### Scenario: LED-015.a An MT940 file is read by the MT940 source
- **WHEN** `alex` adds an MT940 statement named `statement.txt` with 2 entries for an unknown account in `Example BV`
- **THEN** the account SHALL be created in `Example BV` with 2 transactions, and a transaction's trace SHALL name the adapter `mt940` and its version

#### Scenario: LED-015.b A file in no supported format
- **WHEN** a user imports a plain text file that is neither CAMT.053 nor MT940
- **THEN** the import SHALL be refused with a reason naming CAMT.053 and MT940, and the ledger SHALL be unchanged

### Requirement: LED-016 Money in sentences
For the areas in view the Money API SHALL return, in minor units and each with the items behind it: what is left to pay on open or partly paid invoices that are not `sales` (REC-006); what is owed on such `sales` invoices; the VAT of the current period so far (VAT-008) and the day it is due; and the net worth (NW-004, NW-009) with its change over 30 days. The owed and VAT figures SHALL come only when a VAT-filing scope (VAT-019) is in view.

#### Scenario: LED-016.a Household only
- **GIVEN** in `Household` an open bill of `€ 86,40` and a partly paid bill of `€ 100,00` with `€ 40,00` paid, and no scope in view that files a VAT return
- **WHEN** the Money API answers for `Household`
- **THEN** it SHALL return `€ 146,40` to pay with both bills behind it, the net worth with its change, and no figure for what is owed or for VAT

#### Scenario: LED-016.b Business in view
- **GIVEN** today is `2026-12-09`, the filing scope `Business` with quarterly periods, an open `sales` invoice of `€ 1.815,00`, and VAT lines in the fourth quarter so far
- **WHEN** the Money API answers for `Business`
- **THEN** it SHALL return `€ 1.815,00` owed with that invoice behind it, and the VAT of the quarter so far due on `2027-01-31`

### Requirement: LED-017 Accounts
The Money API SHALL return the bank accounts (LED-008) and holdings (NW-001) of the areas in view, each with its name (what the user called it, else what the bank calls it, if anything), its kind (LED-033), the last four characters of its IBAN, or else of the number its bank shows for it, where it has one, its area, and its latest balance or value with its date (NW-003), or none. A list of payments SHALL be able to be narrowed to one account.

#### Scenario: LED-017.a An account and its payments
- **GIVEN** a current account and a business account with a generated `FAKE` IBAN each, each with two transactions
- **WHEN** the Money API lists the accounts, and then the payments of the business account
- **THEN** both accounts SHALL be listed with the last four characters of their IBAN and their balance, and only the two transactions of the business account SHALL be listed

### Requirement: LED-018 The state of a payment
Each transaction SHALL have one state for the person: `matched` when it has a confirmed `pays` link (REC-001); else `needs_you` when a card on Today is about it (BRF-008); else `no_paper_needed` when its scope files no VAT return or it is on a savings or investment account (LED-033); else `no_paper_yet`.

#### Scenario: LED-018.a Four states
- **GIVEN** a transaction with a confirmed `pays` link, one with an open question about it, one in `Household` with neither, and one in `Business`, which files a VAT return, with neither
- **WHEN** the Money API lists them
- **THEN** their states SHALL be `matched`, `needs_you`, `no_paper_needed` and `no_paper_yet`

#### Scenario: LED-018.b Savings in a business
- **GIVEN** a savings account in `Business`, which files a VAT return, with interest of `9.12` `EUR`
- **WHEN** the Money API lists it
- **THEN** its state SHALL be `no_paper_needed`

### Requirement: LED-019 In and out
The Money API SHALL list the transactions of the areas in view, newest first, 50 at a time, each with its payee (LED-031), date, amount, area, state, the title of the document it is matched to if any, the documents proposed for it (REC-005) with their link, title, date, amount and area, whether it has a card on Today, and its category (CAT-002). The list SHALL be able to be narrowed to one category.

#### Scenario: LED-019.a The newest first
- **GIVEN** 60 transactions in `Household`, the newest one matched to `Eneco, bill for November`
- **WHEN** the Money API lists them
- **THEN** it SHALL return the 50 newest, the first with the title `Eneco, bill for November`, and a way to get the next 10

#### Scenario: LED-019.b A proposed paper comes with the row
- **GIVEN** a transaction of `-86.40` `EUR` with one proposed `pays` link to `Linde, invoice 3391`, and one with two proposed links
- **WHEN** the Money API lists them
- **THEN** the first SHALL carry that invoice with its link, and the second both documents

#### Scenario: LED-019.c Narrowed to a category
- **GIVEN** in `Household` a payment to `Supermarkt Groen` in `Groceries` and one to `Example Pizzeria` in `Eating out`
- **WHEN** the Money API lists the payments, and then those in `Groceries`
- **THEN** each payment SHALL carry its category, and the second list SHALL hold only the payment to `Supermarkt Groen`

### Requirement: LED-020 A payment, opened
The Money API SHALL return for one transaction: its amount, state, what the bank says (its description, counterparty and booking date as imported, LED-011, or the payee of LED-031 when the bank named none), the documents it pays with the reason of the match, the documents proposed for it, and where it was put: its area and the folder of the matched document. When it pays no document yet, it SHALL also return the papers it may be linked to (LED-026).

#### Scenario: LED-020.a Opened
- **GIVEN** a transaction of `€ 142,10` with the description `Direct debit, customer 55 20 183`, matched by the unique matcher to `Eneco, bill for November` in `Bills/Energy`
- **WHEN** a user opens it
- **THEN** the answer SHALL hold the amount, `matched`, the description, the document with the matcher's reason, and `Household`, `Bills/Energy`

### Requirement: LED-022 The Money screen
The app SHALL have a Money place: the figures as sentences, each with a highlighted figure and `How so?` unfolding what is behind it; `In and out`, with on its heading line a category filter, always there, and an account picker showing `All accounts` or the picked account with its balance; what comes back (SUB-008), folded on a phone; and where the money went (BUD-003). An opened payment SHALL show its amount, state, what the bank says and where it was put. There SHALL be no chart.

#### Scenario: LED-022.a How so, and one account
- **GIVEN** the synthetic world
- **WHEN** a user opens Money, presses `How so?` on what is left to pay, picks the business account in the account picker above In and out, and opens a payment
- **THEN** the bills behind the figure SHALL unfold, the picker SHALL show the business account with its balance, only the business account's payments SHALL be listed, and the payment SHALL open in place with its state

#### Scenario: LED-022.b Where it went, and one category
- **GIVEN** the synthetic world
- **WHEN** a user opens Money, presses `How so?` on what went out this month, and presses `Groceries`
- **THEN** every category with spending this month SHALL be listed with its amount, the page SHALL scroll to In and out, which SHALL show `Groceries` under its heading and only payments in `Groceries`, and pressing `Groceries` there again SHALL show every payment

#### Scenario: LED-022.c A category from the filter button
- **GIVEN** the synthetic world
- **WHEN** a user opens Money, presses the filter button beside `In and out` and picks `Eating out`
- **THEN** the list SHALL hold `Every category` and every category with spending this month with its amount, and In and out SHALL show only payments in `Eating out`

#### Scenario: LED-022.d What comes back, folded on a phone
- **GIVEN** the synthetic world on a phone
- **WHEN** a user opens Money, and then presses `Show what comes back`
- **THEN** Comes back SHALL first show only that button with how many things come back, and then every row

#### Scenario: LED-022.e The filter while payments are not sorted
- **GIVEN** a payment this month that is not sorted yet, and none in a spending category
- **WHEN** a user opens Money, presses the filter button beside `In and out` and picks `Not sorted yet`
- **THEN** the list SHALL hold `Every category` and `Not sorted yet` with its amount, and In and out SHALL show only the payments that are not sorted yet

### Requirement: LED-023 A payment's sheet
An opened payment SHALL show, in this order: its amount and state; In short, why (LED-032); the question cards on Today about it, answered right there through Today, except a proposed `pays` link; `Could it be?`, its proposed papers (LED-025); what the bank says; Related, the papers it pays; `Match a paper` when it pays none (LED-026); its category with why it is there; and where it was put. `Improve this` (UIX-036) SHALL offer another category (CAT-004).

#### Scenario: LED-023.a A payment's question comes with it
- **GIVEN** the synthetic world, with a payment that a question on Today asks about
- **WHEN** a user opens that payment and a matched payment through the API
- **THEN** the first answer SHALL hold the question's card with its answers, and the second SHALL hold none

#### Scenario: LED-023.b The question answered on the payment
- **GIVEN** a payment of `€ 240,00` to `Bakker Dakwerken` with the question `Home or business?`
- **WHEN** a user opens it in Money and presses `Business`
- **THEN** the question SHALL be answered with a way to undo it, and the payment SHALL show what the bank says and the papers it pays

#### Scenario: LED-023.c A payment's category
- **GIVEN** the synthetic world, with a payment to `Supermarkt Groen` in `Groceries` because of the user's earlier choice
- **WHEN** a user opens it in Money, and under `Improve this` presses `Move to another category` and `Eating out`
- **THEN** the sheet SHALL first show `Groceries` with why it is there, and then `Eating out` with a way to undo it

#### Scenario: LED-023.d A payment not sorted yet
- **GIVEN** a payment without a category
- **WHEN** a user opens it in Money, and under `Improve this` presses `Pick a category`, presses `New category`, enters `Hobby` and presses `Add`
- **THEN** the sheet SHALL first say once that it couldn't be sorted, and then `Hobby` with a way to undo it

### Requirement: LED-024 Money never pays
No call made from the Money screen SHALL reach a bank or an account. The Money API SHALL change nothing but which documents a transaction pays (LED-025, LED-026) and what a user says about a subscription (SUB-007, SUB-016, SUB-019) or an account (LED-033, NW-011, NW-013). The screen SHALL say under its title that autodo can only look and cannot pay or move money.

#### Scenario: LED-024.a Only links change
- **WHEN** the contract of the Money screen is checked
- **THEN** every endpoint that is not a `GET` SHALL be one of confirm, not this, undo, link a paper, not a subscription, it has stopped, give it another name, set the dates, change the contract, add an account by hand, update its value and change an account, and the screen SHALL show the sentence that autodo cannot pay or move money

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
A payment that pays no document SHALL offer `Match a paper`: the invoices and receipts in its currency that are not `paid`, in any area, not already linked to it, with the same amount first and then by the days between their date and the booking date, at most 20, narrowed by a part of their title. Picking one SHALL link it as REC-009 says, with `Undo`.

#### Scenario: LED-026.a Likely papers first
- **GIVEN** a payment of `-349.00` `EUR` in `Business`, an open invoice of `349.00` `EUR` in `Business`, an open receipt of `47.95` `EUR` in `Household`, a paid invoice of `349.00` `EUR`, and an invoice of `349.00` `USD`
- **WHEN** a user opens the payment, and then narrows by `receipt`
- **THEN** the papers SHALL be the open invoice and then the receipt, and after narrowing only the receipt

#### Scenario: LED-026.b Linked with Undo
- **GIVEN** a payment that pays no document and an open invoice of the same amount
- **WHEN** a user picks the invoice under `Match a paper`, and then presses `Undo`
- **THEN** the payment SHALL first be `matched` to it with the user as actor, and then pay nothing again

### Requirement: LED-027 A bank fetch is an import
Each fetch of an account SHALL be imported like a statement file (LED-010, LED-011): the bank's answers kept as one raw object and an import batch naming the connection and adapter version. A fetched transaction SHALL be identified by the bank's transaction id and never added twice. Its trace SHALL name the connection, the fetch and its position in it, and return the bank's answer.

#### Scenario: LED-027.a The same transactions fetched twice
- **GIVEN** an account whose fetch returned 4 booked transactions
- **WHEN** the next fetch returns the same 4 and 1 more
- **THEN** the account SHALL have 5 transactions, the import result SHALL say 1 new and 4 already known, and the store SHALL hold one raw object per fetch

#### Scenario: LED-027.b From a fetched transaction to the bank's answer
- **WHEN** the trace of a fetched transaction is read
- **THEN** it SHALL name the connection, the fetch time, the adapter and its version, and return the bank's answer that held it

### Requirement: LED-028 One account from two sources
An account that a bank connection and statement files, or statement files in two formats, give (the same IBAN and currency) SHALL be one account. A transaction that two such sources hold SHALL be kept once: the same when both give the bank's entry reference and it is equal, or else when the booking date, amount and counterparty IBAN are equal, counting identical ones on one day apart (LED-010.c). Each source SHALL be in its trace.

#### Scenario: LED-028.a A statement after a fetch
- **GIVEN** an account with 3 fetched transactions
- **WHEN** a CAMT.053 statement for the same account is imported that holds those 3 and 2 more
- **THEN** the account SHALL have 5 transactions, and the import result SHALL say 2 new and 3 already known

#### Scenario: LED-028.b A fetch after a statement
- **GIVEN** an account known from an MT940 statement with 2 transactions without entry references
- **WHEN** a bank connection is made for that account and its first fetch holds the same 2 and 1 more
- **THEN** the account SHALL keep its area and have 3 transactions

#### Scenario: LED-028.c The same payments in another file format
- **GIVEN** an account known from a CAMT.053 statement with 3 transactions, two of them on one day with the same amount and counterparty IBAN
- **WHEN** an MT940 statement for the same account is imported that holds those 3 and 1 more, and then imported again
- **THEN** the results SHALL say 1 new and 3 already known, and then 0 new and 4 already known, the account SHALL have 4 transactions, and the same SHALL hold with the formats the other way around

#### Scenario: LED-028.d Undoing one of two formats
- **GIVEN** an account whose 5 transactions are in both an imported CAMT.053 file and an imported MT940 file
- **WHEN** a user undoes the import that came first, and then imports both files again
- **THEN** the account SHALL have those 5 transactions after the undo and after each import

### Requirement: LED-029 A fetch must add up
A fetch SHALL be checked: the balance the first fetch of an account started from, with every payment since and the interest counted (LED-038), SHALL equal the booked balance the bank reports. When it does not, its payments SHALL be added all the same, and what is left SHALL be the account's difference (LED-040). The account's balance SHALL be the bank's booked balance of the latest fetch, with its date. LED-034 covers investments.

#### Scenario: LED-029.a A fetch that adds up
- **GIVEN** an account whose last fetch left `1000.00` `EUR`
- **WHEN** a fetch returns transactions `-123.45` and `50.00` and a booked balance of `926.55` `EUR`
- **THEN** both transactions SHALL be added and the account SHALL show `926.55` `EUR` with the fetch's date

#### Scenario: LED-029.b A fetch that does not add up
- **GIVEN** the same account
- **WHEN** a fetch returns the same transactions and a booked balance of `926.50` `EUR`
- **THEN** both transactions SHALL be added, the account SHALL show `926.50` `EUR` and a difference of `-0.05` `EUR`, and the connection SHALL NOT say `Needs you`

### Requirement: LED-030 Where an account's payments come from
The Money API SHALL say for each bank account (LED-017) where its payments come from: the bank connection with the time of its last fetch, or statement files with the date of the latest statement.

#### Scenario: LED-030.a A fetched account and a statement-file account
- **GIVEN** an account fetched from the connection `Fakebank` today at `03:10`, and an account read only from a statement of `2026-12-08`
- **WHEN** the Money API lists the accounts
- **THEN** the first SHALL name `Fakebank` with that fetch time, and the second statement files with `2026-12-08`

### Requirement: LED-031 Who was paid
Each transaction SHALL have a payee, read without a model from what the bank says, which stays as imported: the counterparty, or who was paid through it when it is a payment service and the bank says so. Without a name it SHALL be the shop of a card payment, else the start of the description without references. The IBAN of the transaction's own account SHALL NOT be the payee's, unless the user has that IBAN in two currencies.

#### Scenario: LED-031.a A card payment
- **GIVEN** a bank that gives a card payment no counterparty name, the account's own IBAN, and the description `BCK*LUNCHROOM ABC 0104 - EXAMPLETOWN - Terminal XX000001 - 17-12-2026 16:21 - CONTACTLOOS`
- **WHEN** the payment is fetched and opened in the Money API
- **THEN** its payee SHALL be `LUNCHROOM ABC`, and the description SHALL be as the bank gave it

#### Scenario: LED-031.b Through a payment service
- **GIVEN** a payment to `STICHTING DERDENGELDEN BUCKAROO` with a mandate reference and `Huurhulp regio Oost: HO-000001 Kosten voor inschrijving` as its description
- **WHEN** the Money API lists and opens it
- **THEN** its payee SHALL be `Huurhulp regio Oost`, and what the bank says SHALL still name `STICHTING DERDENGELDEN BUCKAROO`

#### Scenario: LED-031.c A payment service that doesn't say
- **GIVEN** a payment to `Stichting Mollie Payments` with the description `Order 1234`
- **WHEN** the Money API lists it
- **THEN** its payee SHALL be `Stichting Mollie Payments`

#### Scenario: LED-031.d Found by the shop's name
- **GIVEN** the payment of LED-031.a
- **WHEN** a user searches for `lunchroom`
- **THEN** the payment SHALL be found with the title `LUNCHROOM ABC`

#### Scenario: LED-031.e Card payments that all start the same
- **GIVEN** two card payments without a counterparty name, `CARD-1000000001 Card transaction of 69.59 EUR issued by Example Market EXAMPLETOWN` and `CARD-1000000002 Card transaction of 12.00 EUR issued by Example Bakery EXAMPLETOWN`
- **WHEN** the Money API lists them and opens the first
- **THEN** their payees SHALL be `Example Market` and `Example Bakery`, and the first SHALL NOT be counted with the second in its In short

### Requirement: LED-032 In short on a payment that needs no paper
A payment that needs no paper SHALL show no state, in its sheet and its row. Its In short SHALL say the first that applies: how often it comes back and when next (SUB-008); how many payments went to the same name, or came from it, in its calendar month and their total; the day and amount of the one before it. With none of these, and between the user's own accounts, there SHALL be no In short.

#### Scenario: LED-032.a In short says something, or is not there
- **GIVEN** in `Household`, three payments to `Supermarkt Groen` in December of `58.12`, `31.40` and `12.00` `EUR`, one to `Example Pizzeria` on `2026-12-06` after one of `41.00` `EUR` on `2026-11-14`, one to `Example Vet`, and a monthly subscription paid on `2026-12-03`
- **WHEN** a user opens one of each on `2026-12-08`
- **THEN** the first SHALL say 3 payments in December and `€ 101,52`, the second `14 November 2026` and `€ 41,00`, the third SHALL have no In short, and the last SHALL say it comes back every month, next around 3 January

### Requirement: LED-033 A kind per account
Every account SHALL have a kind: `everyday`, `savings` or `investments`. A new account SHALL get the kind its bank gives, else `everyday`. A user SHALL be able to change an account's kind, name and, for investments, the amount put in earlier through the logged action `ledger.change_account`, with Undo. Neither a later fetch nor a later statement SHALL change what a user set.

#### Scenario: LED-033.a The bank says it is savings
- **GIVEN** a bank that calls one account a savings account and says nothing about another
- **WHEN** both are fetched for the first time
- **THEN** the first SHALL be `savings` and the second `everyday`

#### Scenario: LED-033.b Changed by a user
- **GIVEN** an `everyday` account with a payment of `-500.00` `EUR` in `Shopping`, placed by the model
- **WHEN** `alex` calls it `Holiday savings` of kind `savings`, the account is fetched again, and `alex` undoes the change
- **THEN** after the fetch it SHALL still be `Holiday savings` of kind `savings` with the payment in `Between your accounts`, and after the Undo it SHALL be `everyday` with its old name and the payment in `Shopping`

### Requirement: LED-034 The value of an investment account
A source of an investment account SHALL give its total value on a day, and the account's balance SHALL be that value, with its date. It SHALL NOT be checked against the transactions, since the market moves it. Everything else SHALL be imported as LED-027 says.

#### Scenario: LED-034.a The market moved
- **GIVEN** a fake broker whose account was worth `1000.00` `EUR` at the last fetch
- **WHEN** a fetch gives a value of `1130.00` `EUR`, a deposit of `100.00` `EUR` and a dividend of `6.40` `EUR`
- **THEN** both transactions SHALL be added, the account SHALL show `1130.00` `EUR` with the fetch's date, and the connection SHALL NOT say `Needs you`

### Requirement: LED-035 Transactions of an investment account
A source of an investment account SHALL give its deposits, withdrawals, dividends and interest, each with that type, from as far back as it can. A dividend or interest MAY be negative, as a correction. Buying and selling inside the account SHALL NOT become transactions. A fetch that holds a transaction in another currency than the account's SHALL be refused as a whole.

#### Scenario: LED-035.a A dividend corrected
- **GIVEN** an investment account with a dividend of `6.40` `EUR` this year
- **WHEN** a fetch gives a dividend of `-1.40` `EUR`
- **THEN** the account SHALL have both, and its dividends this year SHALL be `5.00` `EUR`

#### Scenario: LED-035.b Another currency
- **GIVEN** an investment account in `EUR`
- **WHEN** a fetch gives a dividend of `5.00` `USD`
- **THEN** nothing of that fetch SHALL be added, and the connection SHALL say `Needs you` and name the account and `USD`

### Requirement: LED-036 What a savings or investment account did
For one savings or investment account the Money API SHALL return its interest and dividends this calendar year, what was moved in less what was moved out this year, and for an investment account its gain: its value less what was put in. What was put in SHALL be its deposits less its withdrawals, plus an amount a user MAY give for deposits its source no longer has (LED-033).

#### Scenario: LED-036.a Savings
- **GIVEN** today is `2026-12-09` and a savings account with this year's interest of `261.60` and `24.80` `EUR`, and `2900.00` `EUR` moved in
- **WHEN** a user picks it in Money
- **THEN** Money SHALL say `€ 286,40` interest this year and `€ 2.900,00` moved in

#### Scenario: LED-036.b Investments
- **GIVEN** an investment account worth `3150.40` `EUR` with deposits of `3000.00`, a withdrawal of `200.00` and a dividend of `41.20` `EUR` this year
- **WHEN** a user picks it in Money
- **THEN** Money SHALL say `€ 2.800,00` put in, up `€ 350,40`, and `€ 41,20` in dividends this year

#### Scenario: LED-036.c Older deposits
- **GIVEN** that account
- **WHEN** `alex` gives `150.00` `EUR` as put in earlier
- **THEN** Money SHALL say `€ 2.950,00` put in, up `€ 200,40`

### Requirement: LED-037 Accounts by kind in Money
The account picker (LED-022) SHALL group the accounts as everyday, savings and investments, and end with `Add an account` (NW-011). With a savings or investment account picked, Money SHALL say what it did (LED-036, NW-012) above its transactions. A move between two of the user's own accounts (CAT-002, CAT-006) SHALL be listed once, as it left, while all accounts are in view.

#### Scenario: LED-037.a The picker
- **GIVEN** the synthetic world, with a current account, a savings account and an investment account
- **WHEN** a user opens the account picker and picks the investment account
- **THEN** the list SHALL group them under `Everyday`, `Savings` and `Investments`, and In and out SHALL show what that account is up above its transactions

#### Scenario: LED-037.b A move is listed once
- **GIVEN** a move of `300.00` `EUR` from the current account to the savings account, both fetched
- **WHEN** the Money API lists the payments of all accounts, and then those of the savings account
- **THEN** the first list SHALL hold only the `-300.00` `EUR`, and the second the `300.00` `EUR`

### Requirement: LED-038 Interest only in the balance
For an account of which a user said that its interest is only in the balance (LED-040, LED-041), a difference SHALL be counted as interest by itself when it is at most 5% a year of the balance over the days since interest was last counted plus 10 days. It MAY be negative. A larger difference SHALL NOT be counted as interest, not even in part. Counting SHALL be in the Logbook with its reason.

#### Scenario: LED-038.a Interest after a holiday
- **GIVEN** an account whose interest a user said is only in the balance, and whose fetch of `2026-12-29` left `1000.00` `EUR`
- **WHEN** the fetch of `2026-12-30` returns a transaction of `-20.00` and a booked balance of `980.35` `EUR`
- **THEN** the transaction SHALL be added, `0.35` `EUR` SHALL be counted as interest, and the account SHALL have no difference and ask nothing

#### Scenario: LED-038.b Too much for interest
- **GIVEN** the same account
- **WHEN** the fetch of `2026-12-30` returns no transactions and a booked balance of `1025.00` `EUR`
- **THEN** no interest SHALL be counted, and the account SHALL show a difference of `25.00` `EUR`

#### Scenario: LED-038.c A payment that was pending
- **GIVEN** the same account, where `-0.35` `EUR` was counted as interest for a payment that was still pending
- **WHEN** the next fetch returns that payment of `-0.35` and the same booked balance
- **THEN** the payment SHALL be added, the interest SHALL be `0.00` `EUR` in all, and the account SHALL have no difference

#### Scenario: LED-038.d Not interest after all
- **GIVEN** an account with `0.35` `EUR` counted as interest
- **WHEN** a user changes it to interest that comes as a payment
- **THEN** the interest SHALL be gone, the account SHALL show a difference of `0.35` `EUR`, and Undo SHALL bring the interest back

### Requirement: LED-039 One line of interest a month
Money SHALL show the interest of LED-038 as one line per account and calendar month, `Interest, <month>`, under Income and in the interest of LED-036. Opened, it SHALL say that it was worked out from the balance and show the balance, the balance without interest, and the period. It SHALL trace to the fetches it was worked out from, and SHALL NOT ask for a paper.

#### Scenario: LED-039.a Three days, one line
- **GIVEN** an account with interest of `0.06`, `0.06` and `0.18` `EUR` counted on three days in December
- **WHEN** a user picks the account in Money
- **THEN** there SHALL be one line `Interest, December` of `0.30` `EUR` under Income, and the account SHALL say `€ 0,30` interest this year

#### Scenario: LED-039.b How it was worked out
- **GIVEN** that line and a balance of `980.30` `EUR`
- **WHEN** a user opens it
- **THEN** it SHALL show `€ 980,30`, `€ 980,00` without interest and `€ 0,30`, no `Match a paper`, and What happened SHALL name the fetches

### Requirement: LED-040 A difference on an account
An account with a difference SHALL say in Money how much and since when. Once a difference has been there for 7 days, the account SHALL ask what it is: `It's interest`, which counts it and later ones as LED-038 says, or `Use the bank's balance`, which starts again from that balance. Both SHALL be logged actions with Undo. It SHALL NOT make a card on Today. A difference that a later payment explains SHALL go away by itself.

#### Scenario: LED-040.a Asked after a week
- **GIVEN** an account of another bank with a difference of `1.09` `EUR` since `2026-12-01`
- **WHEN** a user picks it in Money on `2026-12-02` and on `2026-12-09`
- **THEN** it SHALL say the difference on both days, ask what it is only on the second, and Today SHALL have no card about it on either

#### Scenario: LED-040.b It's interest
- **GIVEN** that account on `2026-12-09`
- **WHEN** a user presses `It's interest`, and the next fetch is `0.12` `EUR` more than its payments explain
- **THEN** `Interest, December` SHALL be `1.21` `EUR`, and the account SHALL ask nothing

#### Scenario: LED-040.c Use the bank's balance
- **GIVEN** that account on `2026-12-09`
- **WHEN** a user presses `Use the bank's balance`, and then `Undo`
- **THEN** the difference SHALL be gone without any interest, and after `Undo` it SHALL be there again

### Requirement: LED-041 Asked once on Today
When an account whose bank can add interest to the balance (SEB-011) first has a difference that fits interest (LED-038), Today SHALL ask once whether it is interest, naming the account and the amount. Yes SHALL count that difference and later ones as LED-038 says. No SHALL count nothing, and Today SHALL NOT ask it again for that account. The question SHALL NOT hold back payments, SHALL come at most once per account, and the answer SHALL have Undo.

#### Scenario: LED-041.a Yes, and never again
- **GIVEN** an account at `Wise` with `1000.00` `EUR`, about which nothing was said
- **WHEN** a fetch leaves `0.35` `EUR` unexplained, a user answers yes on Today, and the next two fetches leave `0.06` `EUR` more each
- **THEN** Today SHALL have asked once, and the interest SHALL be `0.47` `EUR`

#### Scenario: LED-041.b No
- **GIVEN** that account and its question
- **WHEN** a user answers no, and the next fetch leaves `0.06` `EUR` more
- **THEN** no interest SHALL be counted, the account SHALL show a difference of `0.41` `EUR`, and Today SHALL NOT ask again

#### Scenario: LED-041.c Not answered yet
- **GIVEN** that account and its question, left open
- **WHEN** the next fetch returns a transaction of `-12.00` `EUR` and leaves `0.06` `EUR` more
- **THEN** the transaction SHALL be added, and Today SHALL still have one question, now about `0.41` `EUR`
