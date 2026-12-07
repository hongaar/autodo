## Why

The release workflow signs every image digest with keyless cosign (REL-005), and `/install` tells users how to
check a digest by hand. The launcher pulls by the digest in `releases.json` but never checks that signature, so a
tampered `releases.json` (or a compromised site) could point it at any image. When the user already has `cosign`
installed, the launcher can do that check itself before it runs an image. The owner chose (issue #72, option A):
when cosign is on `PATH` and the check fails, refuse to run the image, with a clear message and an explicit
override; without cosign, behave as today.

## What Changes

- New requirements **LCH-013** (the check) and **LCH-014** (the override): before `autodo install` and `autodo upgrade` pull a digest, the launcher runs
  `cosign verify <image>@<digest>` against the release workflow's identity
  (`https://github.com/hongaar/autodo/.github/workflows/release.yml@refs/heads/main`) and the GitHub Actions OIDC
  issuer, when `cosign` is on `PATH`.
- A failed check stops the command before anything is pulled, stopped, created or run. The message says the
  signature did not verify, shows cosign's own output, and names the override.
- The override is the option `--skip-signature-check` on `install` and `upgrade` (and so on `install.sh`, which
  passes its arguments on). It skips the check and prints a warning that it did.
- Without `cosign` on `PATH` nothing changes: no check, no extra output.
- Out of scope: requiring cosign (the owner chose not to), `rollback` (it returns to a digest this instance
  already ran, see design), `upgrade --check` (it pulls nothing), and `upgrade --to` (#71).
- Tweak alongside: the `/install` page's verify section says the launcher runs this check itself when cosign is
  installed (copy only; WWW-003.a is unchanged).

## Capabilities

### New Capabilities
None.

### Modified Capabilities
- `platform/launcher`: ADDED LCH-013 (LCH-013.a to .d) and LCH-014 (LCH-014.a). No existing scenario changes.

## Scenario IDs

| ID | Status | Scenario |
|---|---|---|
| LCH-013.a | added | Install verifies the digest before pulling it |
| LCH-013.b | added | Failed check stops install |
| LCH-013.c | added | Failed check stops upgrade, old version keeps running |
| LCH-013.d | added | No cosign, no change |
| LCH-014.a | added | Explicit override |

## Constitution check

- **P14** (one host-side helper that only drives the runtime): the launcher gains one more host program it may
  call, `cosign verify`, next to the download tool and the checksum tool it already uses. The call is read-only,
  optional, made only when the user installed cosign, and stores nothing of the launcher's own (cosign keeps its
  own Sigstore trust cache in the user's home, as it does when run by hand). The launcher still drives no other
  program to change host state. Not a violation; it strengthens P14's "pull only the published digest".
- **P1** (no update calls from the app): unchanged. The check runs in the launcher, on the host, only when a user
  runs `install` or `upgrade`; the app makes no calls.
- **P8** (recoverable): a failed check changes nothing, so the running instance and its state stay as they were.
- P2, P3, P16: not touched. No data, no money, no app actions.

## New outbound hosts

Yes, from the **host-side launcher only**, and only when the user has cosign installed: `cosign verify` contacts
the registry the launcher already pulls from (`ghcr.io`) and the Sigstore public-good services it trusts by
default (its TUF root, `tuf-repo-cdn.sigstore.dev`, and the transparency log, `rekor.sigstore.dev`). These are the
same calls the manual check on `/install` makes today. No app egress, no LLM egress.

## Impact

- `launcher/autodo`: a verify step in `install` and `upgrade`, and the new option.
- `tests/contract/launcher/`: a fake `cosign` on `PATH` that records its arguments and exits as told.
- `site/templates/install.html`: one sentence.
- `docs/runbooks/release.md` unchanged; `changelog.d/launcher-cosign-verify.md` added.
