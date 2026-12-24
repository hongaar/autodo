# Android app on Google Play's internal test (android-play-upload)

## Why
The app is installed by hand from a CI artifact. On Google Play, a phone updates it by itself. Google Play takes
new versions through an API after a first bundle uploaded by hand, so releases can deliver them (#270).

## What changes
- CI builds a signed Android App Bundle next to the test APK, for the first upload by hand.
- After each stable release, a separate workflow uploads the app to the internal testing track, only when the app
  changed since the previous stable release. Promotion to production stays the owner's click in Play Console.
- The app carries the release's version. Its version code follows from that version, so nobody bumps it by hand.
- The release workflow itself stays free of repository secrets (REL-005.b).

## Scenarios
Added: REL-023.a, REL-023.b, REL-023.c, REL-023.d, REL-023.e. None modified or removed.

## Constitution check
- P1, P2: an instance sends nothing new. GitHub's runner sends the app's bundle, built from the public source, to
  Google Play. No user data is involved.
- P7: publishing a build to testers is the owner's standing instruction for each release; the workflow reaches no
  other track.
- Secrets: the upload key stays in the build job. Google sign-in uses GitHub's short-lived identity token, so no
  Google key is stored. The job that talks to Google never sees the upload key.

## Outbound hosts
None for autodo. CI only: Google's sign-in and Play Developer API, from the upload job.
