## MODIFIED Requirements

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

## ADDED Requirements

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
