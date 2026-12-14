# Contributing to autodo

Thanks for helping. autodo handles people's mail, documents and money, so a few rules are firmer here than in
most projects. [docs/constitution.md](docs/constitution.md) overrides everything, including this file.

## Before you start

- **Bugs and ideas** go in GitHub issues. Use synthetic examples only.
- **Security problems** go through a private report, never a public issue. See [SECURITY.md](SECURITY.md).
- For anything bigger than a small fix, open an issue first, so we can agree on the approach before you write
  code.

## Synthetic data only

The repository, issues and pull requests never contain real data: no real names, mail, IBANs, BSNs, documents,
screenshots of a real instance or credentials. Fixtures use fake names, `example.com` addresses and test IBANs.
Values that look sensitive are built at runtime in tests, not written as literals. The guardrail lint and
betterleaks enforce this on every commit.

autodo is a generic product. Write specs, docs and examples for roles ("a small Dutch BV", "a second person in
the household"), not for your own setup.

## Spec first

The specs in `openspec/specs/` are the source of truth, and code is derived from them
([OpenSpec](https://github.com/Fission-AI/OpenSpec), ADR 0001). A change takes one of three lanes:

| Lane | When | What to submit |
|---|---|---|
| **Tweak** | Looks, copy, refactors, tests, tooling: no scenario's WHEN/THEN changes | The change itself |
| **Quick spec** | A small behaviour change inside an existing capability | A delta spec under `openspec/changes/<id>/`, with tests and code, in one PR |
| **Full spec** | A new capability, removed or renamed requirements, a new outbound host or LLM egress, or anything touching money, privacy, secrets, external effects or the constitution | First a PR with the proposal only (proposal, design, tasks, delta specs). Code follows once a maintainer approves it |

Every scenario has at least one test tagged `@pytest.mark.spec("<ID>")`, with the ID as a literal string.
Requirement and scenario IDs are never reused or renumbered.

## Development setup

See [README.md](README.md): the dev container is the reference environment, and the host setup works on Linux
and WSL2.

- Inner loop: `uv run python -m tools.gate --fast`
- Before you open a pull request: `uv run python -m tools.gate` (or `scripts/dev gate`, which is what CI runs)
- If you add a runtime dependency, regenerate the notices: `uv run python -m tools.notices`

## Pull requests

- Branch from `main` and use [Conventional Commits](https://www.conventionalcommits.org/).
- A PR that finishes a spec change names the change id, and archives the change. Archiving updates the living
  specs; delete the folder it creates under `openspec/changes/archive/` in the same PR.
- A PR that changes a living spec adds a changelog fragment, `changelog.d/<change-id>.md`, written for the people
  who use autodo (see [changelog.d/README.md](changelog.d/README.md)). The `changelog` gate checks it.
- Link the issues the PR touches (`Closes #n`).
- CI runs every gate inside the dev container, without secrets. It must pass.

## Licence

autodo is licensed under [AGPL-3.0-or-later](LICENSE). By submitting a contribution you agree that it is
licensed under the same terms. There is no CLA.
