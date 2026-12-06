# Changelog fragments

Every change to a living spec under `openspec/specs/` adds one fragment here, named after the change:
`changelog.d/<change-id>.md`. The `changelog` gate checks this (spec REL-003). At release,
`uv run python -m tools.release prepare <version>` folds the fragments into `CHANGELOG.md`.

```markdown
---
type: new
---
You can now see what changed after an upgrade.
```

- **type**: `new`, `better`, `fixed`, `heads-up` (something the user must know or do), or `internal` (nothing
  a user notices; it satisfies the gate and stays out of the changelog).
- **breaking** (optional, `heads-up` only): `breaking: true` when the change breaks the compatibility promise of
  the current major version (ADR 0013 §2), for example when an older 1.x state no longer opens.

The types decide the next version (spec REL-010): a breaking fragment makes it a major release, a `new` one a
minor release, and anything else a patch release. A major release always ships as a release candidate first
and goes to stable only when someone runs `prepare --promote`. So pick the type for what the change does to the user,
and the version follows.
- **text**: one to three sentences, at most 400 characters, for the people who use autodo: what they can do
  now, not how it was built. No code, scenario IDs or issue numbers.
