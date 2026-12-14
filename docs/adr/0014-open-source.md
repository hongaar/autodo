# ADR 0014: Open source

- Status: accepted 2026-12-04 (licence AGPL-3.0-or-later and a fresh public repo, chosen by the owner)
- Date: 2026-12-03

## Context
The owner wants the whole project to be open source, starting with the first stable release of autodo
(ADR 0013). The development repository is private today. Making it public touches more than the code:
- **Git history**: 37 commits, all with the owner's personal commit email. Some docs also hold the owner's
  personal context (business, banks, hardware, household). None of that is a secret, but P2's spirit says it does not belong in public.
- **Issues and PRs**: GitHub keeps the edit history of issue bodies and comments, and shows it to anyone who can
  read the issue. Scrubbing an issue's text does not scrub its history.
- **Third-party code**: vendored daisyUI (MIT), Tailwind CLI (MIT, dev-only), the Proton Drive CLI (MIT) and the
  SQLCipher community wheel (BSD-style) ship in the image or the repo.
- **CI**: a public repo runs workflows for fork PRs. The gate uses only fakes and synthetic fixtures, so it needs
  no secrets. Release signing is keyless (OIDC) and runs only on tags.

## Decision
1. **Publish a fresh public repo `hongaar/autodo`** from a scrubbed tree, with one initial commit, rather than
   flipping the existing repo to public. The development repository is archived as a private record of the alpha, with its
   issues and PRs. Reasons: no history rewrite or force-push (which the repo rules forbid), and issue edit
   history never becomes public. The cost is losing the commit history and issue links in public, which matter
   little after 37 commits.
2. **Scrub before publishing**, in a change `open-source-readiness`:
   - a full-history secret scan plus a check for personal identifiers, on the tree that gets published
   - owner-specific context moves out of `docs/` into the private archive. Public docs describe the product, not
     the owner's household or business. Generic examples replace specific ones (a "BV" stays a valid example)
   - every remaining doc, spec and fixture is read once with P2 in mind
3. **Licence: AGPL-3.0-or-later** (recommended, owner decides). autodo is self-hosted by design (P1). AGPL keeps
   anyone who turns it into a hosted service obliged to share their changes, which matches the constitution's
   "no hosted backend" stance. MIT is the alternative if the owner prefers the widest reuse.
4. **Community files**: `LICENSE`, `README.md` (what it is, install link to autodo.now, how to develop),
   `CONTRIBUTING.md` (spec-first lanes, synthetic data only, the gate), `SECURITY.md` (private vulnerability
   reporting through GitHub), `CODE_OF_CONDUCT.md`, and `THIRD_PARTY_NOTICES` generated from the lock files plus
   the vendored and bundled binaries. No CLA: contributions come in under the project licence.
5. **The open roadmap** (open issues of #1 and the backlog) is recreated in the public repo with scrubbed text.
   Closed history stays in the archive.
6. **Commit identity**: commits to the public repo use the owner's GitHub noreply address, set in that clone's
   git config.

## Consequences
- The release step's checklist gets the readiness change, and two owner-only actions: create the public repo,
  and set the GHCR package and Pages to public.
- GitHub Pages and GHCR are free and public for the public repo, which settles the hosting choice in ADR 0013.
- The agent rules in `CLAUDE.md` point at `hongaar/autodo` once it exists. P2 matters more: anything an agent
  writes to an issue is public from then on.
- Fork PRs run the gate without secrets. Workflows never use `pull_request_target` with a checkout of the PR head.

## Amendment 2026-12-04 (change `open-source-readiness`)
- autodo is designed and built as a generic product. Questions only the owner could answer are not recorded
  anywhere: `docs/open-questions.md` is removed, and open product questions are spike issues.
- `openspec/changes/archive/` is not kept in the tree. A change is archived (which updates the living specs)
  and its archive folder is removed in the same PR. The alpha's record stays in the archived development repo.
