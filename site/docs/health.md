# System health

What each line under **How I am doing** means, and what to do when one of them needs you.

In the Back office, **This installation** has **How I am doing**: a check of everything I need to work. When
something needs you, Today says so too.

## Where your data is stored {#storage}

I write, read back and remove a small test file where your data is stored, and check that the backup in your
cloud storage belongs to this data.

- **I can't use the place your data is stored:** check the disk this computer runs on, or the cloud storage
  connection under **Connections**.

## The backup {#backup}

- **No cloud storage is connected:** your data is only on this computer. [Connect cloud storage](/docs/cloud-storage/#connect).
- **Nothing has been copied to cloud storage yet**, or **the last copy was made more than two days ago:** press
  **Make one now** under **Connections**. Remember that I only make backups while someone is logged in after a
  restart.
- **The latest copy to cloud storage failed:** the message with it says why. **Sign in again** under
  **Connections** fixes most of them.

## Mailboxes {#mail}

- **I can't reach it**, **the login failed** or **its security certificate changed:** see
  [When mail doesn't work](/docs/mail/#problems).
- **It is behind:** I haven't read it for two hours. It usually catches up by itself.

## What I do on my own {#jobs}

I read mail, make backups and more on a schedule. When one of them went wrong the last time, I name it, and the
changes on the same page say what happened. Fix the cause, and it runs again on its own.

## Free disk space {#disk-space}

I warn when the disk with my data has less than 10 GB or 10% free, and alarm below 2 GB. When it runs out,
saving and backups stop. Make room on that disk.

## Which computer makes changes {#computers}

With more than one computer on the same data, this line says which one makes the changes. See
[More than one computer](/docs/cloud-storage/#more-computers).

## Calendar feed {#calendar-feed}

When the link for Proton or Google Calendar is on, I check that it is on the internet. See
[What the warnings mean](/docs/calendar-feed/#warnings).

## Encrypt your disk {#disk-encryption}

I lock my own data, so I don't need your disk to be encrypted. Encrypting it anyway (BitLocker, FileVault or
LUKS) still protects everything else on the computer. I can't check it for you.
