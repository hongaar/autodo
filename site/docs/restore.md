# Restore

How to get your data back on a new computer, or back into autodo when you forgot your password.

Your backup in your cloud storage is the only way to get your data back after a computer breaks. Without a
[connected cloud storage](/docs/cloud-storage/#connect), there is nothing to restore from.

## On a new computer {#new-computer}

1. [Install autodo](/#install) on the new computer and open the address it shows.
2. Paste the setup code.
3. Choose **Use your existing data**.
4. Sign in to the same Proton Drive or Google Drive account as before, and pick your autodo data.
5. Name this computer.
6. Unlock it:
   - **With your password**, if you remember it. When the old computer still counts as the one making changes,
     **Take over** shows up once it hasn't been seen for ten minutes.
   - **With the recovery key** from your sheet, if you don't. Enter your login name, the recovery key and a new
     password.
7. I download the newest backup and check it before I keep it. If it doesn't check out, I keep nothing and say
   what is wrong.

## Forgot your password {#forgot-password}

On the login page, press **Forgot your password?**. Enter the recovery key from your sheet and choose a new
password.

## After a bad upgrade {#bad-upgrade}

`autodo upgrade` copies your data before it upgrades, and rolls back by itself when the new version doesn't
start. When something is wrong later, `autodo rollback` goes back to the version before the last upgrade, with
the data from then. Changes made since the upgrade are lost.

On a NAS, the [nightly update](/docs/nas/#nightly) copies your data and goes back by itself in the same way.

## Keep the backup folders {#keep-folders}

Don't delete or rename my folders in your cloud storage. A restore needs them. To move one, use **Change the
folder** in autodo ([Cloud storage](/docs/cloud-storage/#folders)). I never check the backup on a
schedule, so a damaged backup only shows up when you restore from it.
