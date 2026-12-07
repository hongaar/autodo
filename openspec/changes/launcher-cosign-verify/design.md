## Context

The launcher (`launcher/autodo`, POSIX `sh`) resolves a channel to `image@digest` from `releases.json`, then pulls
and runs that digest. The release workflow signs each pushed digest with keyless cosign; its certificate identity
is `https://github.com/hongaar/autodo/.github/workflows/release.yml@refs/heads/main` and the issuer is
`https://token.actions.githubusercontent.com` (the same values `tools/site` renders on `/install`).

There are no ports or adapters here: the launcher is host-side tooling outside `src/autodo`, and core is not
touched.

## Goals / Non-Goals

**Goals:** check the signature of every digest the launcher is about to run for the first time, whenever cosign
is available; fail closed when the check fails; offer one explicit, visible way past it.

**Non-Goals:** shipping or requiring cosign; verifying SBOM or provenance attestations; verifying on `rollback`;
`upgrade --to` (#71).

## Decisions

1. **Verify before pulling.** `cosign verify` reads the signature from the registry by digest and doesn't need the
   image locally. Checking first means a failure leaves nothing behind: no pulled image, no volume, no stopped
   container. Alternative: pull, verify, then `image rm` on failure. More runtime calls and more to undo.
2. **Exact identity, not a regexp.** `--certificate-identity` with the `refs/heads/main` URL, the same command
   `/install` shows. The release workflow only runs on `main` (push or `workflow_dispatch`), so the exact
   identity is right and tighter than the runbook's regexp.
3. **Any non-zero exit fails closed.** cosign uses exit 1 for both "bad signature" and "could not reach Sigstore".
   The launcher can't tell them apart reliably, so it treats both as a failed check, prints cosign's last lines so
   the user sees which it was, and names the override. Being offline with cosign installed therefore needs the
   override; that is the cost of option A.
4. **Override: `--skip-signature-check`** on `install` and `upgrade`. A long, explicit name so it isn't typed by
   habit. It is not remembered in the settings file: each use is a deliberate choice, and it prints a warning.
   No environment variable, so a stray export in a shell profile can't silently turn the check off.
5. **Not on `rollback`.** Rollback returns to the previous digest, which this instance already ran (and checked,
   if cosign was installed then). It is also the recovery path, and may run offline. Checking again would only
   block recovery. The owner can ask for it; it would be one more scenario.
6. **Cosign present = `command -v cosign` succeeds.** No version probing; cosign 2 and later verify keyless
   signatures without extra flags. An older cosign that fails the check falls under decision 3.
7. **Output.** On success one line, `Signature verified: <image>@<short digest>`. Cosign's own output is kept
   quiet on success and shown (last 20 lines, on stderr) on failure.

## Data leaving the machine

Only from the launcher, only with cosign installed: the image reference and digest go to `ghcr.io` (already
contacted for the pull) and cosign fetches Sigstore's TUF root and looks the signature up in the Rekor
transparency log. Nothing about the instance, its settings or its data is sent.

## Risks / Trade-offs

- [Sigstore outage blocks installs for cosign users] → the message names `--skip-signature-check`; users without
  cosign are unaffected.
- [Release identity changes (workflow renamed, other branch)] → every check fails at once. Mitigation: the
  identity lives in one place in the launcher, next to the one in `tools/site`; a guardrail test asserts both
  match, so a rename has to change both.
- [`releases.json` points at a different, validly signed autodo digest (downgrade or channel swap)] → not covered
  by a signature check; LCH-005.c (never downgrade) still applies. Out of scope here.
