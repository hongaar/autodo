# Android demo and policy link

## Why
Google's reviewers must reach every part of the app without an autodo of their own, and every app on Google Play
needs a link to its privacy policy inside the app. Today someone without an autodo sees only Connect. Part of #270.

## What Changes
- Connect offers **Look around with made-up data**. It opens a demo that is built into the app: autodo's own screens
  with the synthetic world (DEV-006). It makes no connection, needs no login, and starts over each time it is opened.
- Every screen of the demo has a line, "Made-up data", with **Connect your own**.
- This phone says so in the demo. Notifications can't be turned on there, and a shared file isn't kept.
- Connect and This phone link to the privacy policy on autodo.now, which opens in the phone's browser. The policy
  gets a sentence about the demo.
- The demo is in English only for now, whatever the phone's language.
- **Constitution P1 (1.17 to 1.18).** To the paragraph about the app for phones, after "nothing but that address […] the
  opaque marks of the last answer", this is added:

  > The app may also hold a demo: autodo's screens with made-up data, built into the app and marked as such on every screen. It makes no
  > connection, and it never shares storage, session or trust with an instance.

## Capabilities
### New Capabilities
None.

### Modified Capabilities
- `clients/android`: added APP-010 (a, b, c, d, e) and APP-011 (a). Nothing modified or removed.

## Impact
- **Constitution:** P1 changes as above. P2 holds: the demo is the synthetic world only. P3 holds: the demo performs no
  effects outside the app.
- **No new outbound host and no LLM egress.** The policy link is opened by the phone's browser, not by the app.
- The app's bundle grows by 1 to 2 MB. The Android builds first build the frontend.
- Google Play: the Data safety answers don't change.
