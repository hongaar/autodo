# Runbook: restore

Your data's off-machine copy is in your cloud storage ([cloud-storage.md](cloud-storage.md)). Restoring it on a
new computer arrives with the next change of step 7c, `cloud-sharing-lease`: setup will offer to use the data
already in your cloud storage, sign in to it, and ask for the recovery key on your printed sheet.

Until then:
- **Keep this computer's volume.** `autodo upgrade` keeps a copy of the volume from before each upgrade, and
  `autodo rollback` goes back to it ([container.md](container.md)).
- **Forgotten password:** use the recovery key on the login page (*Forgot your password?*).
- **Do not delete** the `autodo-<vault id>` folder in Google Drive or `/autodo/<vault id>` in Proton Drive: it is
  what a restore will use.

Nothing checks the cloud copy on a schedule (constitution P8); a damaged copy shows up only when you restore from
it. A restore drill may come back later.
