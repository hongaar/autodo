# accounting/vat-reporting Specification

## Purpose

The Dutch VAT (BTW) return of a scope, prepared from its invoices, receipts and bank transactions and
explained per box, never filed (P3). A scope files returns by enabling the `vat` module in its own module
list (P11). Invoices and receipts hold a direction and VAT lines in integer minor units (P10), read by the
document extraction and stored only through an undoable tool (P16). Every figure traces to the documents
and entries it came from (P4).

## Requirements

### Requirement: VAT-001 Scopes that file a VAT return
The `vat` module SHALL be declared. A scope that enables `vat` in its own module list (SCP-004) SHALL file VAT returns, covering itself and every descendant that inherits that list. A descendant with its own list enabling `vat` SHALL file its own return and SHALL NOT be covered by its ancestor's. The VAT pages SHALL list the filing scopes, and each return SHALL name the scopes it covers. No behaviour SHALL depend on a scope's name (P11).

#### Scenario: VAT-001.a A scope that enables vat files returns for its subtree
- **GIVEN** `Example BV` with its own module list enabling `vat`, its child `Projects` that sets nothing, and `Household` without `vat`
- **WHEN** a user opens the VAT pages
- **THEN** `Example BV` SHALL be listed, its return SHALL name `Example BV` and `Projects` as covered, and `Household` SHALL have no return

#### Scenario: VAT-001.b A descendant with its own list files its own return
- **GIVEN** `Example BV` enabling `vat`, and its child `Example Holding` with its own list that also enables `vat`
- **WHEN** a user opens the return of `Example BV`
- **THEN** it SHALL NOT cover `Example Holding`, and `Example Holding` SHALL be listed as a filing scope of its own

### Requirement: VAT-002 The filing period
Each filing scope SHALL have a period length of `month`, `quarter` or `year`, `quarter` by default, set on its VAT page. Periods SHALL be calendar months, quarters or years. A change SHALL be recorded in the audit log.

#### Scenario: VAT-002.a Changing the period
- **GIVEN** `Example BV` filing with the default period
- **WHEN** `alex` sets its period to `month`
- **THEN** its returns SHALL be per calendar month instead of per quarter, and the audit log SHALL record the change by `alex`

### Requirement: VAT-003 VAT lines
An invoice or receipt in a scope covered by a return SHALL be able to hold a direction (`sales` or `purchase`) and one or more VAT lines. Each line SHALL hold a rate, a percentage with at most 2 decimals from `0%` to `100%`, a kind (`domestic`, `reverse charge`, `EU` or `outside EU`), a net amount and a VAT amount, both integer minor units in the document's currency (P10). A credit note SHALL have negative amounts.

#### Scenario: VAT-003.a Lines in minor units
- **GIVEN** an invoice of `121.00` `EUR` in `Example BV`
- **WHEN** direction `purchase` and one line `21%` `domestic` with net `100.00` and VAT `21.00` are stored
- **THEN** the invoice SHALL hold that line with `10000` and `2100` minor units

### Requirement: VAT-004 The vat.set_lines tool
The `vat` module SHALL declare the tool `vat.set_lines` (effect `internal`, default `act_with_undo`), and VAT lines SHALL be stored only through it. Its inverse SHALL restore the lines and direction the document had before. It SHALL refuse a document that is not an invoice or receipt, or that is in no scope covered by a return.

#### Scenario: VAT-004.a Storing and undoing
- **GIVEN** an invoice of `121.00` `EUR` in `Example BV` without VAT lines
- **WHEN** `vat.set_lines` stores lines on it, and a user then undoes the action
- **THEN** the action log SHALL hold the `vat.set_lines` action, and after the undo the invoice SHALL hold no VAT lines

#### Scenario: VAT-004.b Only invoices and receipts in a filing scope
- **GIVEN** a letter in `Example BV` and an invoice in `Household`, which files no return
- **WHEN** `vat.set_lines` is requested for each
- **THEN** both SHALL be refused with a reason, and neither SHALL hold VAT lines

### Requirement: VAT-005 VAT lines from the extraction
When an invoice or receipt is filed in a scope covered by a return, the assistant SHALL store the direction and VAT lines that `document.extract_fields` returned (ARC-013) by requesting `vat.set_lines`, when the answer was confident and the lines are consistent (VAT-007). No other model call SHALL be made for them.

#### Scenario: VAT-005.a Lines from the extraction
- **GIVEN** a fake model that answers for `document.extract_fields` type `invoice`, amount `121.00` `EUR`, direction `sales`, one line `21%` `domestic` with net `100.00` and VAT `21.00`, and confidence `0.9`
- **WHEN** the invoice is filed in `Example BV`
- **THEN** the invoice SHALL hold that line, the action log SHALL hold a `vat.set_lines` action of the assistant, and `document.extract_fields` SHALL be the only model call of the filing

### Requirement: VAT-006 Lines that are not stored
When the answer was not confident, held no VAT lines, or held lines that are not consistent, the invoice or receipt SHALL hold no VAT lines and its VAT SHALL be marked `needs review`. A document filed in a scope that files no return SHALL get no VAT lines and no `vat.set_lines` action, whatever the answer held.

#### Scenario: VAT-006.a An unsure or inconsistent answer stores nothing
- **GIVEN** a fake model that answers with confidence `0.3`, or with lines that add up to `120.00` for an invoice of `121.00` `EUR`
- **WHEN** the invoice is filed in `Example BV`
- **THEN** it SHALL hold no VAT lines, and its VAT SHALL be marked `needs review`

#### Scenario: VAT-006.b Nothing stored outside a filing scope
- **GIVEN** the fake model of VAT-005.a
- **WHEN** the invoice is filed in `Household`, which files no return
- **THEN** it SHALL hold no VAT lines, and the action log SHALL hold no `vat.set_lines` action

### Requirement: VAT-007 VAT lines must be consistent
Lines SHALL be consistent when the document is in `EUR`, their net and VAT amounts add up to its amount, each `domestic` line's VAT is within 1 minor unit of its net times its rate, and each `reverse charge`, `EU` and `outside EU` line has VAT `0`. Net times rate SHALL be computed in integer minor units, rounded half away from zero. `vat.set_lines` SHALL refuse inconsistent lines with a reason naming the failing check.

#### Scenario: VAT-007.a VAT that doesn't match the rate
- **GIVEN** an invoice of `120.00` `EUR`, and one of `121.01` `EUR`
- **WHEN** lines `21%` `domestic` with net `100.00` and VAT `20.00` are stored on the first, and net `100.00` and VAT `21.01` on the second
- **THEN** the first SHALL be refused with a reason naming the rate, and the second SHALL be stored

#### Scenario: VAT-007.b Reverse-charged VAT and other currencies are refused
- **GIVEN** an invoice of `121.00` `EUR`, and one of `121.00` `USD`
- **WHEN** a line `21%` `EU` with net `100.00` and VAT `21.00` is stored on the first, and a line `21%` `domestic` with net `100.00` and VAT `21.00` on the second
- **THEN** both SHALL be refused, the first with a reason naming the kind and the second naming the currency

#### Scenario: VAT-007.c The checks follow the arithmetic
- **WHEN** any net amount, rate, kind and sign are given (property-based)
- **THEN** lines built from the net and its rounded VAT SHALL be consistent for a document of their sum, and changing a `domestic` line's VAT by 2 or more minor units, or the document's amount by any amount, SHALL make them inconsistent

### Requirement: VAT-008 The lines of the return
A return for a period SHALL count the consistent lines of invoices and receipts in its covered scopes dated in the period (invoice basis). Sales: `domestic` `21%` in 1a, `domestic` `9%` in 1b, `domestic` at any other rate above `0%` in 1c, `domestic` `0%` and `reverse charge` in 1e, `outside EU` in 3a, `EU` in 3b. Purchases: `domestic` VAT in 5b; `reverse charge` in 2a, `outside EU` in 4a and `EU` in 4b, each with self-assessed VAT (net times rate) that also counts in 5b.

#### Scenario: VAT-008.a Sales and purchases in the Netherlands
- **GIVEN** in `Example BV`: a sales invoice dated `2027-01-15` with `21%` `domestic` net `1000.00` VAT `210.00`, a sales invoice dated `2027-02-10` with `9%` `domestic` net `200.00` VAT `18.00`, a purchase receipt dated `2027-03-01` with `21%` `domestic` net `100.00` VAT `21.00`, and a sales invoice dated `2027-04-02` with `21%` `domestic` net `500.00` VAT `105.00`
- **WHEN** a user opens the return for the first quarter of 2027
- **THEN** it SHALL show 1a `1000` and `210`, 1b `200` and `18`, 5a `228`, 5b `21` and 5c `207`, and SHALL NOT count the invoice of `2027-04-02`

#### Scenario: VAT-008.b Reverse charge, EU and outside the EU
- **GIVEN** in `Example BV`, dated in the first quarter of 2027: purchases with net `1000.00` `21%` `reverse charge`, `500.00` `21%` `EU` and `300.00` `21%` `outside EU`, and sales with net `250.00` `21%` `reverse charge`, `800.00` `0%` `EU` and `400.00` `0%` `outside EU`, all with VAT `0.00`
- **WHEN** a user opens the return for that quarter
- **THEN** it SHALL show 2a `1000` and `210`, 4b `500` and `105`, 4a `300` and `63`, 1e `250`, 3b `800`, 3a `400`, 5a `378`, 5b `378` and 5c `0`

### Requirement: VAT-009 Whole euros and totals
Each line SHALL hold its exact sums in minor units and the whole-euro figure to enter, rounded in the filer's favour: net and VAT of 1a to 4b rounded down, 5b and 5d rounded up. 5a SHALL be the sum of the whole-euro VAT of 1a to 4b, 5c SHALL be 5a minus 5b, and 5g SHALL be 5c minus 5d: positive to pay, negative to get back.

#### Scenario: VAT-009.a Rounded in the filer's favour
- **GIVEN** sales lines that add up to 1a net `1000.99` and VAT `210.21`, and purchase lines that add up to 5b `20.01`
- **WHEN** a user opens the return
- **THEN** it SHALL show 1a `1000` and `210`, 5a `210`, 5b `21`, 5c `189` and 5g `189`, each next to its exact sum

#### Scenario: VAT-009.b The return follows the sums
- **WHEN** any set of consistent documents with any directions, kinds, rates and signs is given (property-based)
- **THEN** each line's exact sums SHALL equal the sum of its contributions, each whole-euro figure of 1a to 4b SHALL be the largest whole euro not above its exact sum, 5b's the smallest not below, and 5c SHALL equal 5a minus 5b and 5g SHALL equal 5c minus 5d

### Requirement: VAT-010 An explanation per line
Each line of the return SHALL show what it covers in plain words, every contributing document with its date, counterparty, net and VAT and a link to its page, and its exact sums with how they were rounded. Self-assessed VAT SHALL show its computation. The contributions SHALL add up to the line's exact sums. The explanation SHALL be built from the documents and the rules alone, without a model.

#### Scenario: VAT-010.a A line lists its documents
- **GIVEN** the return of VAT-008.a
- **WHEN** a user opens the explanation of 1a
- **THEN** it SHALL say that 1a covers sales in the Netherlands at 21%, list the invoice of `2027-01-15` with net `1000.00` and VAT `210.00` and a link to it, and show `1000.00` and `210.00` rounded down to `1000` and `210`

#### Scenario: VAT-010.b Computed VAT is shown
- **GIVEN** the return of VAT-008.b
- **WHEN** a user opens the explanation of 4b and of 5b
- **THEN** 4b SHALL show `500.00 × 21% = 105.00` for its purchase, and 5b SHALL list the self-assessed VAT of 2a, 4a and 4b as separate contributions that add up to `378.00`

### Requirement: VAT-011 Documents that need attention
Next to the return, the page SHALL list without counting them the invoices and receipts in the covered scopes that are dated in the period and whose VAT `needs review`, that hold no VAT lines or that are not in `EUR`, and those without a date. While any is listed, the return SHALL be marked `incomplete`.

#### Scenario: VAT-011.a Documents that need attention make the return incomplete
- **GIVEN** in `Example BV`, dated in the first quarter of 2027, an invoice whose VAT needs review and an invoice of `121.00` `USD`, and an invoice without a date
- **WHEN** a user opens the return for that quarter
- **THEN** all three SHALL be listed with their reason, none SHALL be counted, and the return SHALL be marked `incomplete`

### Requirement: VAT-012 Payments without a document
From the ledger, the page SHALL list the transactions booked in the period on accounts in the covered scopes that have no confirmed `pays` link (REC-001), as payments without an invoice or receipt. They SHALL NOT make the return `incomplete`, as bank costs and private payments have no document.

#### Scenario: VAT-012.a Unlinked payments are listed
- **GIVEN** on an account in `Example BV`, a debit of `-60.50` `EUR` to `Example Grocer` and a debit of `-121.00` `EUR` with a confirmed `pays` link, both booked in the first quarter of 2027, and no document that needs attention
- **WHEN** a user opens the return for that quarter
- **THEN** only the debit of `-60.50` `EUR` SHALL be listed as a payment without an invoice or receipt, and the return SHALL NOT be marked `incomplete`

### Requirement: VAT-013 Prepared, never filed
The return page SHALL say that autodo prepares the return and does not file it. The `vat` module SHALL declare no tool with an external effect, and preparing, explaining or downloading a return SHALL make no outbound request (P3).

#### Scenario: VAT-013.a Nothing leaves the instance
- **WHEN** the `vat` module's tools are listed, and a return is opened, explained and downloaded with every outbound request recorded
- **THEN** no tool SHALL have an external effect class, no outbound request SHALL be recorded, and the page SHALL say the return is not filed

### Requirement: VAT-014 CSV download
The return page SHALL offer a CSV download with one row per line (rubriek, exact net and VAT, whole-euro net and VAT) and one row per contribution (rubriek, document, date, counterparty, net, VAT), for the administrator.

#### Scenario: VAT-014.a The CSV holds the lines and their contributions
- **GIVEN** the return of VAT-008.a
- **WHEN** a user downloads it as CSV
- **THEN** it SHALL hold a row for 1a with `1000.00`, `210.00`, `1000` and `210`, and a row for the invoice of `2027-01-15` under 1a

### Requirement: VAT-015 VAT lines on the document's page
The page of an invoice or receipt in a scope covered by a return SHALL show its direction and VAT lines, or that its VAT needs review, and the period that counts it. A user SHALL be able to edit them there. Saving SHALL request `vat.set_lines` as that user; consistent lines SHALL clear `needs review`, and inconsistent ones SHALL be refused with the reason, leaving the stored lines unchanged.

#### Scenario: VAT-015.a Editing the lines
- **GIVEN** an invoice of `121.00` `EUR` dated `2027-01-15` in `Example BV` whose VAT needs review
- **WHEN** `alex` saves direction `purchase` and a line `21%` `domestic` with net `100.00` and VAT `21.00` on its page
- **THEN** the page SHALL show the line and the first quarter of 2027, the VAT SHALL no longer need review, and the action log SHALL hold the `vat.set_lines` action of `user:alex`

#### Scenario: VAT-015.b An inconsistent edit is refused
- **GIVEN** the invoice of VAT-015.a with that line
- **WHEN** `alex` saves a line with net `100.00` and VAT `20.00`
- **THEN** the page SHALL show the reason, and the invoice SHALL still hold VAT `21.00`

### Requirement: VAT-016 Other rates in 1c
A `domestic` sales line at a rate other than `21%`, `9%` and `0%` SHALL count in 1c with its net and VAT, and a `domestic` purchase line at such a rate SHALL count its VAT in 5b. Self-assessed VAT at such a rate SHALL use that rate.

#### Scenario: VAT-016.a A sale at another rate
- **GIVEN** in `Example BV` a sales invoice dated `2027-01-20` with a line `6%` `domestic` with net `100.00` and VAT `6.00`
- **WHEN** a user opens the return for the first quarter of 2027
- **THEN** it SHALL show 1c `100` and `6`, and the explanation of 1c SHALL list the invoice with its rate

### Requirement: VAT-017 Private use in 1d
On a return, a user SHALL be able to enter the private use of the period for 1d: a net amount and a VAT amount in `EUR`, which can be changed until a new value is entered. Each entry SHALL be recorded in the audit log. 1d SHALL count the latest entry, rounded down like 1a, and its explanation SHALL name who entered it and when. Without an entry, 1d SHALL be `0`.

#### Scenario: VAT-017.a Entering private use
- **GIVEN** the return of `Example BV` for the first quarter of 2027
- **WHEN** `alex` enters private use with net `300.00` and VAT `63.00`
- **THEN** it SHALL show 1d `300` and `63`, 5a SHALL include `63`, the explanation of 1d SHALL name `alex`, and the audit log SHALL record the entry

### Requirement: VAT-018 Small business scheme reduction in 5d
On a return, a user SHALL be able to enter the reduction under the small business scheme (KOR) for 5d, in `EUR`, recorded in the audit log. autodo SHALL NOT compute whether the scheme applies. 5d SHALL be at most 5c and never below `0`; a larger entry SHALL be capped and the explanation SHALL say so. Without an entry, 5d SHALL be `0`.

#### Scenario: VAT-018.a A reduction is capped at 5c
- **GIVEN** a return with 5c `207`
- **WHEN** `alex` enters a reduction of `150.00`, and later one of `500.00`
- **THEN** 5d SHALL first be `150` with 5g `57`, and then `207` with 5g `0` and an explanation that the entry was capped at 5c
