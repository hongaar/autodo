# Runbook: restore after losing the machine

Recovery is "install the image → restore the backup from the UI with the recovery key → run" (constitution P8,
spec BAK-009).

## What you need

- The **recovery sheet** (the recovery key).
- The **backup folder**: `restic/` and `vault-header.json`, for example from the Proton Drive folder.
- A computer with docker (or podman) and this repository, or the image.

## Procedure

1. Build the image (see [container.md](container.md), section 1).
2. Start it with a **new, empty** `/state` volume and the backup folder mounted at `/backup`:
   ```bash
   docker run -d --name autodo -p 127.0.0.1:8443:8443 \
     -v autodo-state:/state -v <backup folder>:/backup autodo:local
   ```
   If the old instance kept its storage folder outside `/state`, mount an **empty** folder at that same path too.
   The wizard names it if it is missing.
3. `docker logs autodo` shows the setup token. Open <https://localhost:8443/setup> and enter it.
4. Choose **Restore from a backup**, enter `/backup` and the recovery key.
5. autodo restores the latest snapshot into a scratch folder, verifies it against its manifest (database, every
   object), and only then moves it into place. On any failure nothing restored remains, and the page says why.
6. Log in with a password that was valid at the time of the backup. Forgot it? Use the recovery key on the login
   page.
7. Restart the container once, so it serves the restored certificate (the CA your devices already trust).
8. Check the **Health** page, and run a backup from there.

A wrong recovery key counts towards the lockout: five within 15 minutes lock recovery for 15 minutes.

## Quarterly manual drill

Starts at the first stable release (constitution P8 v1.2). During the alpha it is not required.

Do the procedure above on a spare machine or a throwaway volume, with a copy of the backup folder. Note the
result below.

## Drill log
| Date | Type (auto/manual) | Snapshot | Result | Notes |
|---|---|---|---|---|
