# Design: android-app-shell

## Shape
`android/` is a Gradle project (Kotlin, one `app` module, package `now.autodo.app`, minSdk 29, targetSdk 36).
Native screens: Connect (scan with CameraX + ML Kit's bundled barcode model, or type), Out of reach, Put this in
Papers?, This phone. Everything else is the instance's own frontend in one WebView. The app keeps the address and
the pinned fingerprint in its private storage and nothing else.

The Add a phone code is `autodo://connect?u=<address>&fp=<sha256 hex, optional>`. It holds no secret: anyone
who sees it learns only an address that is already private to the household's network.

## Trust
- Publicly trusted certificate (the tailnet name): normal Android trust, nothing pinned.
- The instance CA: the WebView's `onReceivedSslError` proceeds only when the leaf's SHA-256 equals the pinned
  fingerprint for that exact host; every other error cancels. The native API calls (share) use the same check.
  This is pinning, not ignoring errors, and needs a scanned code.

## The bridge
One object, `autodoApp`, injected with `WebViewCompat.addWebMessageListener` restricted to the connected origin,
carrying `{v: 1, ...}` messages: `phone` (open This phone), `version`. The frontend shows This phone in its menu
only when the bridge answers. Adding to it bumps `v`; the frontend checks `v`.

## Passkeys
`WebSettingsCompat.setWebAuthenticationSupport(WEB_AUTHENTICATION_SUPPORT_FOR_APP)` (androidx.webkit). Android
checks the app against the RP's `/.well-known/assetlinks.json`, which the instance serves (WEB-008) with the
Play App Signing and upload certificates' fingerprints, so every household's own host name works. Whether PRF
reaches the page this way is checked on a real phone before notifications are built (plan, slice 2); if it
doesn't, password login still works, and #268's device slots come back.

## Share
The share target reads the file, then posts it to the existing Papers upload endpoint with the WebView's
cookies (CookieManager) and the CSRF header the frontend uses. No new API.

## Tests and tracing
Kotlin unit tests (JUnit, Robolectric for WebView-free logic) carry `@Spec("APP-001.a")`. `spec_trace` learns to
read those literal tags from `android/**/src/test/**/*.kt` and Gradle's JUnit XML. The CI job `android` runs
`./gradlew lint test assembleDebug` and uploads the debug APK and the JUnit XML; the trace check reads that XML
next to pytest's. Locally without the Android SDK, APP-* IDs are checked statically only. WEB-008 and USR-012
are pytest tests as usual.

## Data leaving the machine
None from the instance. The app reaches only the instance's address; Google Play installs it.
