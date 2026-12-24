# ADR 0022: The Android app, a WebView shell in Kotlin

- Status: accepted (owner approval 2026-12-20, change `android-app-shell`)
- Date: 2026-12-20
- Amends: [ADR 0004](0004-stack.md) (Kotlin and the Android toolchain join the stack for `android/`)

## Context
ADR 0019 decided that the Android app is a native shell whose WebView loads the paired instance's own frontend
(the Home Assistant model), published on Google Play from this repository. The stack (ADR 0004) has no language or
build for it, and spec tracing (ADR 0001) only reads pytest tests.

## Decision
- **Code** in `android/`: one Gradle project, Kotlin, minSdk 29 (Android 10), targetSdk 36, package
  `now.autodo.app`. The Gradle wrapper is pinned by checksum. Dependencies are AndroidX (core, appcompat, activity,
  webkit, work), ZXing (`zxing-android-embedded`), which scans the Add a phone code on the phone itself, and for tests
  JUnit 4 and Robolectric, which draws the app's own screens on the JVM. Not ML Kit or Google Play services' scanner, which may send usage metrics to Google. No analytics, crash
  reporting or ads SDK (P1).
- **Two modules.** `core` is plain Kotlin with everything the app decides (reading the Add a phone code, checking
  an address, pinning, which links stay in the app, the bridge, sharing, download names) and its unit tests, run on
  the JVM. `app` is the Android shell around it, kept thin so that what it does is what `core` decided.
- **QR codes** on the instance side (the Add a phone code) are drawn by `segno`, a pure-Python QR library.
- **Tracing.** Kotlin tests carry `@Spec("APP-001.a")` with literal ids. `spec_trace` reads those tags statically
  from `android/*/src/test/**/*.kt` next to the pytest tags. They run in the `android` job, not in the gate, so
  the gate counts a Kotlin test with no result as run (SPT-002.d).
- **CI.** A separate `android` job (GitHub's Ubuntu runner, which has the Android SDK) runs
  `./gradlew :core:test :app:testDebugUnitTest :app:lintDebug :app:assembleDebug` and uploads the test results,
  pictures of the app's own screens, the lint report and the debug APK. `android-test-build.yml` builds the APK and the
  bundle signed with the upload key, which only that job sees.
- **Passkeys** use AndroidX WebKit's web authentication support for the app; the instance serves
  `/.well-known/assetlinks.json` naming the app and accepts the app's own origin (WEB-008).

- **Google Play** (change `android-play-upload`). After a stable release that changed `android/`, `android-play.yml`
  uploads the bundle to the internal testing track (REL-023). The app carries the release's version. Google sign-in is
  workload identity federation, so no Google key is stored. Production is a click in Play Console. Setup:
  [the runbook](../runbooks/android-play.md).
- **Notifications** ask, they are not pushed (change `phone-notifications`): WorkManager asks the instance about every
  15 minutes with a key of the phone's own, which is accepted for that question only (USR-014). The answer is a number
  and one opaque mark per waiting thing, so the app can tell new from old and learns nothing else. No push service and
  no Google Play services.

## Consequences
- A second toolchain in CI, with its own lint and tests. The Python gate stays the gate for everything else.
- The app must keep up with Play's target API level each year.
- Screens stay in `frontend/`: the app adds only Connect, Out of reach, Put this in Papers? and This phone.
