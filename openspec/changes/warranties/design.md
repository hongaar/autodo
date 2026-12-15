# Design: warranties

## Data
No new tables (ADR 0011). A `warranties` module registers `warranty.bought_on` and `warranty.until` (dates, no
deadline rule) and declares the tool `warranty.track` (internal, `act_with_undo`). A thing is a subject; the receipt
and manual are linked `about` it (LNK). "2 years by law" is not stored: it is shown when `warranty.until` is exactly
two years after `warranty.bought_on`. A paper that states two years shows the same words, which is true either way.

## Filing
`document.extract_fields` gains `item`, `item_kind` and `warranty_until` in its schema and instructions (only for a
durable good; no item for groceries, travel, bills or services). After filing, the archive hands the document to
the `warranties` module, as it does for ID papers (IDD-002): if the type is `invoice` or `receipt`, an item is named
and the amount passes the floor (`EUR` ≥ 5000 minor units; another currency has no floor, as no rate is needed to
decide), `warranty.track` is requested as the assistant. A `manual` with an item only links. The subject is found by
name or alias in the document's scope, ignoring case (like SBJ-010), else created with the item kind, or `thing`.

## Ports and adapters
Core holds the key registration, the date arithmetic and the floor; the archive service calls the module. No
adapter changes: the extraction's fields go through the existing LLM gateway, so nothing new leaves the machine.

## UI
What I know: the row's detail lines and a Warranty part in the Change sheet with a form (bought on, until) reusing
the sheet, rows and form parts of CFG-040/041. Papers: the In short of an opened invoice or receipt adds the warranty
line; Related already lists `about` links. Find: the chat's subject read already returns non-sensitive facts.
