# Runbook: restore

Your data's off-machine copy is in your cloud storage ([cloud-storage.md](cloud-storage.md)). That copy is the
only way to get your data back on a new computer (constitution P8, spec `platform/shared-data`).

## Restore a lost or broken computer

1. Install autodo on the new computer and start it (`autodo install`, then open the address it prints).
2. Enter the setup token from the container log.
3. On **This machine**, choose **Use existing data from cloud storage**.
4. Sign in to the same Proton Drive or Google Drive account as before, and pick your autodo data.
5. Name this machine.
6. Unlock:
   - **With your password**, if you remember it. This computer then joins the data like a second computer
     would; if the lost computer still holds the write lease, take it over on the **Cloud storage** page once
     its last heartbeat is more than ten minutes old.
   - **With the recovery key** from your printed sheet, if you don't. Enter your user name, the recovery key
     and a new password, and tick *Take over the write lease*. This only works while no other computer is
     making changes.
7. autodo downloads the newest copy, checks it against its manifest and only then keeps it. If the copy doesn't
   check out, nothing is kept and the page names what is wrong.

The new computer has a new instance identifier. After it holds the write lease, its first sync continues the
history from the restored copy.

## Other situations

- **Forgotten password, computer fine:** use the recovery key on the login page (*Forgot your password?*).
- **Bad upgrade:** `autodo rollback` goes back to the copy of the volume from before the upgrade
  ([container.md](container.md)).
- **Do not delete** the `autodo-<vault id>` folder in Google Drive or `/autodo/<vault id>` in Proton Drive: it is
  what a restore uses.

Nothing checks the cloud copy on a schedule (constitution P8); a damaged copy shows up only when you restore from
it. A restore drill may come back later.
