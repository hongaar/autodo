# Cloud storage and backups

How to keep a locked backup of everything in your own Proton Drive or Google Drive, and use the same data on
more than one computer.

I keep your data on this computer. Cloud storage is the only backup: without it, a broken computer means your
data is gone. The backup is locked, so only autodo can read it, not Google or Proton.

## Connect it {#connect}

In the first questions, or later in the Back office under **Connections**, **Papers and backups**:

- **Google Drive:** I show a link and a code. Open the link on any device, enter the code and allow autodo. I
  only get access to the files I make myself.
- **Proton Drive:** I show a sign-in link. Open it on any device and sign in. I never see your password.

I then make folders of my own there: one for the locked backup, and one for your papers if you keep a readable
copy there. I touch nothing else. One cloud storage at a time: to switch, disconnect the first one. Disconnecting
deletes nothing.

## Choose the folders {#folders}

Your papers go to **autodo papers** at the top of your drive, and the backup to a folder named after your data
(in **autodo** on Proton Drive). To put either somewhere else, press **Change the folder** on its row under
**Papers and backups** and type a path from the top of your drive, such as `Documents/Papers`. I move the folder
there with everything in it and delete nothing.

- A folder that is already there, or a place inside one of my folders, can't be used.
- The backup can't move while another computer uses the same data: it would lose track of it.
- Google Drive lets me see only the folders I made. If you type a folder you already have, such as `Documents`,
  Google Drive shows a second one with that name.
- On Proton Drive, a moved backup isn't listed when you set up another computer: type its folder under **Not
  listed? The folder it is in**.

## Change your papers there {#changes}

The readable copy of your papers works both ways. Every 15 minutes I look at the papers folder first:

- **Move or rename** a file and I move or rename the paper in **Papers** too.
- **Remove** a file and I remove the paper. A business record I must still keep, such as an invoice, I put back,
  and Today says until when.
- **Change** a file, for example by adding notes to a PDF, and it comes in as a new paper that replaces the old
  one. Your version stays as it is.
- **Add** a file to an area's folder and I file it right there. A file at the top of the folder goes the Inbox
  way: I pick the area and folder.
- A folder at the top that isn't one of your areas I leave alone. Areas are made and renamed in the Back office.

Each change shows in **What I did** with **Put it back**. When you change the same paper in autodo before I
looked, autodo's version wins. On Google Drive I can't see files you add yourself, so only moves, renames,
changes and removals come back.

## When the backup runs {#when}

Every hour, when something changed, while you are logged in after a restart. **How often I make a backup** under
**Settings** in the Back office changes that, from every 15 minutes to once a day. **Make one now** under
**Connections** starts one straight away. When the last backup is more than two days old, I warn on Today and in
**How I am doing**.

I keep only the newest backup. Older versions are in your cloud storage's own version history.

## More than one computer {#more-computers}

Several computers can use the same data when they sign in to the **same** cloud storage account. Set up the
second one with **Use your existing data** ([Restore](/docs/restore/) has the steps) and log in with your own
name and password.

One computer at a time makes changes; the others only read, and follow along after each backup.

- **Ask to take over** asks the computer that makes the changes to hand over. It makes a copy first. It
  can take a few minutes before that computer sees the question. An
  unanswered request runs out after an hour.
- **Take over** shows up when that computer hasn't been seen for ten minutes, such as a laptop that was shut.
  Use it only when that computer is really off: if it made changes since its last copy, you get two versions.
- **Two versions of your data:** when two computers made changes apart from each other, I show both and you
  choose the one to go on with. I keep the other aside, and nothing is merged.

Two different accounts can't share the data, also not through a shared folder. Sign every computer in to one
account, or use an account just for autodo.

Mailboxes and AI models on a computer belong to that computer. Elsewhere they show as not reachable here.

## When something is wrong {#problems}

- **Sign in again:** the cloud storage no longer accepts my sign-in. Press **Sign in again** under
  **Connections**. Your folders and backups stay where they are.
- **It can't be reached:** I try again on my own. Check your cloud storage's status page if it lasts.
- **Don't delete my folders** in your cloud storage: a restore needs them. Move them only with **Change the
  folder**.
