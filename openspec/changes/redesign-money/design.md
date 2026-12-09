# Design: Money

## Context

Transactions come from imported statements (LED), are matched to documents (REC), carry VAT through
documents (VAT) and add up to net worth (NW, FX). The base gives the folder `money`,
`api/contracts/money.py`, `?area=` and the kit.

## Decisions

**D1. A read model over existing services.** A core service composes the figures from REC-006, VAT-008 and
NW-004/NW-009; the API adapter maps it. Nothing is stored for Money.

**D2. "Left to pay" and "owed"** use the invoice's direction (VAT-003): `sales` is owed to you, anything else
with an amount is to pay. Outside a VAT-filing scope documents have no direction and count as to pay, which
is what a household has. Not limited to "this month": documents have no due date field yet; the outlook on
Today shows what is due soon.

**D3. The VAT due day** is the last day of the month after the period (the Dutch rule for monthly and
quarterly returns; yearly returns end of March). autodo prepares, never files (VAT-013). "Set aside" on the
screen means the VAT owed so far; reading a tax savings account is not part of this change.

**D4. Net worth's change** is the same computation on the date 30 days earlier, in the same currency or
converted total; when either side cannot be computed, no change is returned.

**D5. The fourth state, `no_paper_yet`.** The screens name three states. A payment in a VAT-filing area with
no paper and no card needs a fourth word, or it would read as fine. The frontend shows it as "No paper yet".

## Risks / Trade-offs

- [Figures disagree with the old VAT page] → both read VAT-008; contract tests compare them on the world.
