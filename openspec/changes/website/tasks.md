## 1. Inputs and fixtures

- [ ] 1.1 Synthetic fixtures under `tests/fixtures/synthetic/site/`: release records (valid, wrong channel, bad digest, missing field), a compiled `CHANGELOG.md` with `1.1.0-rc.1`, `1.0.0`, `1.0.0-rc.2` and an HTML-bearing entry, a `changelog.d/` fragment, launcher stubs
- [ ] 1.2 `tools/site/inputs.py`: read and validate release records and the changelog (the one place the `release-pipeline` formats live); tests for WWW-005.c

## 2. Build

- [ ] 2.1 `site/` sources: templates, `site.css` (system fonts, light and dark), `features.toml`, `copy.toml`
- [ ] 2.2 `tools.site build`: render pages, `CNAME`, `.nojekyll`, deterministic output; tests for WWW-001.a, WWW-001.b
- [ ] 2.3 Home page with features split by the stable version; tests for WWW-002.a, WWW-002.b, WWW-002.c
- [ ] 2.4 Install page, with and without the launcher; tests for WWW-003.a, WWW-003.b
- [ ] 2.5 Changelog page with `markdown-it-py` (HTML disabled) in the dev group; tests for WWW-004.a, WWW-004.b, WWW-004.c
- [ ] 2.6 `releases.json` per channel with the next-falls-back-to-stable rule; tests for WWW-005.a, WWW-005.b
- [ ] 2.7 Launcher copies and `SHA256SUMS`; tests for WWW-006.a, WWW-006.b
- [ ] 2.8 `tools.site preview` on `127.0.0.1`

## 3. Checks

- [ ] 3.1 Post-render check for CSP, scripts, inline styles and handlers, off-site assets; tests for WWW-007.a, WWW-007.b
- [ ] 3.2 Structure check (lang, one h1, landmarks, skip link, nav); test for WWW-008.a

## 4. Deploy

- [ ] 4.1 `.github/workflows/site.yml` (dispatch and call only, Pages permissions, ref guard, SHA-pinned actions, `github.token` for `gh release download`); contract tests for WWW-009.a, WWW-009.b
- [ ] 4.2 Guardrail self-check (GRD-009) still passes with the new workflow

## 5. Docs and close-out

- [ ] 5.1 README: link to autodo.now; `docs/capabilities.md`: `site/website` living after archive
- [ ] 5.2 Changelog fragment `changelog.d/website.md` (type `new`), required by the `changelog` gate (REL-003) once `release-pipeline` is merged
- [ ] 5.3 Add the `site` job to `release.yml` after `publish` (`uses: ./.github/workflows/site.yml`; `contents: read`, `pages: write`, `id-token: write`), which REL-005.b accepts. Agreed with `release-pipeline` (PR #66): it can't add the job before `site.yml` exists on `main`. If #66 isn't merged yet, do it in a follow-up right after it is
- [ ] 5.4 Tick the website item on #34; maintainer tasks stay open there (DNS, Pages source)
- [ ] 5.5 Run `uv run python -m tools.gate`; every gate passes
