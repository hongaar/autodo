# Design: remove the restore drill

## Constitution P8, new text (v1.8)
Header line: `**Version 1.8 (<date>, change `remove-restore-drill`).**`

P8 bullets after the change (bullets 1–5 unchanged and omitted here):

> - During the alpha, a release may sync to cloud storage before it can restore from it in the UI. The alpha
>   ends when the owner declares the first stable release by publishing tag `v1.0.0` on the `stable` channel.
>   Release candidates (`v1.0.0-rc.N` on `next`) are still alpha.
> - From `v1.0.0`, an issue whose work changes stored data is done only when an automated test in the gate
>   proves that a generation holding that data restores completely from a cloud storage copy.

Removed:
> - An automated restore drill runs monthly and downloads from the cloud storage.
> - (alpha) restores are not drilled by hand and the drill does not gate roadmap steps
> - From `v1.0.0`, a manual drill from a clean environment runs quarterly. A roadmap step is complete only
>   when … and while the latest drill has not failed.

"Roadmap step" becomes "an issue whose work changes stored data", matching how `CLAUDE.md` and
`docs/roadmap.md` already describe closing issues.

## Decisions

**D1. Past `drill` runs are kept and ignored.** Instances already have `drill` runs in the job-run table, some
possibly failed. Deleting them would rewrite history (P16 accountability), so they stay. Warnings (JOB-004),
the `jobs` health check (HLT-004.c) and the health page's job list consider only the current jobs, so an old
failed drill doesn't become an undismissable "failed job" warning. This is JOB-004.c. The glossary labels for
`drill` stay, so old runs and actor `job:drill` still read well in the audit log.

**D2. Restore verification stays.** STO-010 (verifying a downloaded generation against its manifest) is used by
restore, not only by the drill, so it stays unchanged. Only the drill's download-to-scratch wrapper goes.

**D3. No replacement warning.** Nothing replaces the drill warning on Home or System status. The 48-hour sync
warning (STO-012.a, HLT-004.a) stays.

**D4. Requests to start `drill` are refused** like any unknown job: the `Cloud storage` page's run route accepts
only `sync`, and the health page's job starter only current jobs (JOB-005 already says "any job").

## Ports and adapters
No port changes beyond dropping `drill` from the job list in `ports/jobs.py`. Core (`generations`, `health`,
`scheduler`) loses its drill rules; the cloud module loses the drill job; the web adapter loses the button,
route and texts. Nothing new leaves the machine; the drill's cloud downloads stop.
