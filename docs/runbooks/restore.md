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

During the alpha (constitution P8), restores are not drilled by hand. The monthly automated drill downloads the
cloud copy and checks it.
