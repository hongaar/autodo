# Runbook: system health

The **Health** page lists every check with its status (`OK`, `WARN`, `FAIL`), a summary, a fix hint, and when the
checks ran (spec `platform/system-health`). Every page shows an indicator that links to it, and an alert when a
check fails. The indicator uses results at most 5 minutes old, and the health page runs the checks afresh.

The health page also lists the jobs with their latest run and when each is due next, with *Run now* buttons.

## The checks

### `storage`
Writes, reads back and deletes a probe object in the storage folder, and compares the vault header there with
the unlocked vault. With cloud storage connected, it also lists the cloud folder and compares its `vault.json`.
It fails when the folder is read-only or missing, its vault header is missing or belongs to another vault, or the
cloud storage can't be listed or wants you to sign in again (then it links to the Cloud storage page).

### `cloud-storage`
Fails when no cloud storage is connected, when no sync succeeded in the last 48 hours, or when the latest drill
failed. Warns when no drill succeeded in the last 35 days. See [cloud-storage.md](cloud-storage.md).

### `jobs`
Warns for each job whose latest run failed, with its message.

### `disk-space`
Measures the filesystem holding `/state`. Fails below 2 GiB free, and
warns below 10 GiB or 10% free.

## Advice that isn't a check

autodo encrypts its own data, so it no longer needs the host's disk encryption. Encrypting the host's disk
(BitLocker, FileVault, LUKS) is still recommended. autodo can't check it from inside the container.
