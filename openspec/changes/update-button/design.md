# Design

## D1 A link on a laptop, a nightly task on a NAS
Something outside the container has to replace it. Rejected:
- the runtime's socket in the app or in a sidecar such as Watchtower: root on the host (ADR 0013)
- a DSM administrator login kept in autodo: far more access than an update needs
- the app replacing its own code inside the container: the image and what runs would differ
- a task that looks every minute: the owner doesn't want it for something this rare

A link needs nothing between updates, but works only where the browser and the launcher share a computer. A NAS has no
browser, so there a task has to look, and once a night is often enough.

## D2 The link carries nothing
The registered command is fixed and leaves the link's text out, so a page that opens `autodo://anything` can only make the
launcher ask its question. Yes means the newest version of the instance's channel, as `autodo upgrade` does.
- Windows: `HKCU\Software\Classes\autodo`. Linux: a `.desktop` file with `Terminal=true` for `x-scheme-handler/autodo`.
- Only the default instance registers it, so test instances never take it over.

## D3 When the page shows which button
- **Update**: the container was started with `AUTODO_UPDATE_LINK=1` and the page was opened as `localhost`.
- **Update tonight**: `autodo update-wanted` was called in the last 48 hours.
- Else the steps. Both facts are known without configuration, so nobody has to say what kind of install this is.

After **Update** the page asks the API for the running version until it changes, then loads again. The vault is locked by
then, so the login shows.

## D4 The note is readable while autodo is locked
The task runs at night, often after a restart, when the vault is locked. The note is a small file in the instance state,
outside the encrypted database: whether an update is wanted, when a task last looked, and the version that didn't start.
None of that is about the users.

## D5 The user pastes the NAS script
It runs as root, so autodo never supplies it at run time: that would let the container decide what root runs. The script is
in the NAS guide and in the repository, where the tests run it against a fake `docker`. It finds the project, its file and
the state volume from the container's own Compose labels, so it holds no paths.

A restored copy of the state brings the note back, which would start the same failing update every night. So after going
back the script reports the version that didn't start, which clears the note.

## Ports and adapters
No new port. The note belongs to the instance state, next to `instance.json`; core only compares versions. Nothing leaves
the machine.
