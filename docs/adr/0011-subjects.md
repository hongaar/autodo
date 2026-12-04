# ADR 0011: Subjects

- Status: accepted (owner approval 2026-12-02, change `subjects-decision`)
- Date: 2026-12-02
- Extends: ADR 0009

## Context
Scopes (ADR 0009) say who administers an item: the BV, the household, a person. Much of daily admin is about
*things*: a passport expires, a car needs its APK, a house gets a WOZ assessment, a washing machine has a
warranty. One item can be about several of them, and those things cross scopes: the BV leases a car that a
person drives. Without a shared notion of these things, each module invents its own, and the assistant can't
gather "everything about the car" as context.

## Options
1. Tags on items. Simple, but a tag has no identity, no facts and no relations, so it can't carry an APK date
   or tell two people with the same first name apart.
2. A typed record per kind (Person, House, Car with fixed fields). Validates well, but every new kind needs
   code, the field lists never end, and behaviour gets tied to kind names, which P11 forbids for scopes.
3. **Subjects as thin anchors: an item with a name and a kind (both data), facts held in memory, optional
   well-known fact keys that modules register, and links.**

## Decision
Option 3.
- **A subject is an item of kind `subject`:**
  - a display name, and a **subject kind** (person, house, car, pet, appliance, …)
  - Subject kinds are data, created by users or by the assistant. No code branches on a subject kind's name.
- **Facts** about a subject are memory facts (ADR 0009) anchored to that subject instead of to a scope. They
  have the same source pointer and confidence, and show on the memory page and the subject's page.
- **Well-known keys:**
  - A fact may carry a well-known key, such as `nl.rdw.apk_expiry` or `id_document.expiry`.
  - Modules register their keys, each with a value type (date, text, money, identifier), a default
    sensitivity, whether it identifies a subject, and optionally a deadline rule with a lead time.
  - Behaviour (deadlines, matching, completeness prompts) keys off well-known keys, never off the subject kind.
  - Facts without a well-known key are allowed, and are used as context only.
- **Scope:** a subject belongs to exactly one scope, the one that administers it (P11). Items from any scope
  can link to it. Moving a subject to another scope is a logged action.
- **Links** (the links capability):
  - Items link to the subjects they are about with an `about` link. One item can be about several subjects.
  - Subjects link to each other with typed links such as `owns`, `lives_at`, `leases` and `member_of`.
- **Created by the assistant:**
  - Extraction workloads propose subjects and `about` links. The assistant creates them on its own.
  - Exact identifying facts (licence plate, postcode and house number, policy number) resolve deterministically
    to an existing subject. Fuzzy matches on names propose a link with a confidence.
  - `subject.create`, `subject.merge` and `subject.move_scope` are `internal` tools with a default autonomy of
    `act`. Each is logged and can be undone (P16). A merge moves the links and facts onto one subject and
    keeps a redirect from the merged one.
- **Sensitivity:**
  - Every fact has a sensitivity flag. A well-known key sets its default. Hard identifiers (P5), including
    passport and ID-card numbers, are always sensitive.
  - Sensitive facts are never put into any LLM prompt, local or hosted. They are shown in the UI and used by
    deterministic matchers only.
- **Context:** a workload's context is the scope's effective context, followed by the non-sensitive facts of
  the subjects the item is about and the names of subjects one link away, within the workload's context
  budget.
- **Redaction:** the names, addresses and identifying facts of known subjects form a deterministic redaction
  list. Before a payload leaves the machine, matches are replaced with stable placeholders such as
  `[PERSON_1]` or `[CAR_1]` and restored in the answer. This runs whether or not a local model is reachable.

## Consequences
- Backlog items such as identity document expiry, APK and insurance, and WOZ become a set of well-known keys
  with deadline rules, plus extraction that fills them, instead of separate data models.
- Subjects hold the most sensitive data in the system (people with birth dates, addresses and document
  numbers). The sensitivity flag and the redaction list are required in the first SBJ change, not later.
- Automatic creation produces duplicates ("J. Doe", "Jan Doe"). Merge must exist from the start, and the
  briefing shows subjects the assistant created recently.
- The memory page groups facts by scope and by subject.
- The archive's taxonomy bootstrap and search across everything can use subjects as folders and facets.
