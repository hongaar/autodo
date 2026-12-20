# Design: android-app-shell

## Shape
`android/` is a Gradle project with two modules: `core`, plain Kotlin with every decision the app makes (reading
the code, checking an address, pinning, which links stay in, the bridge, sharing, download names) and its unit
tests, and `app`, the Android shell around it (package `now.autodo.app`, minSdk 29, targetSdk 36). Native screens:
Connect (scan with ZXing on the phone itself, or type), Out of reach,
Put this in Papers?, This phone. Everything else is the instance's own frontend in one WebView. The app keeps the
address, the pinned fingerprint and the pinned CA certificate in its private storage, out of backups, and nothing
else.

The Add a phone code is `autodo://connect?u=<address>&fp=<sha256 hex, optional>`. It holds no secret: anyone
who sees it learns only an address that is already private to the household's network.

## Trust
- Publicly trusted certificate (the tailnet name): normal Android trust, nothing pinned.
- The instance CA: the code carries the SHA-256 fingerprint of the instance CA's certificate. On connect the app
  fetches `/tls/autodo-ca.crt` from the address, and keeps it only when its fingerprint equals the code's and the
  certificate the instance showed is signed by it, valid and names the host. Afterwards the WebView's
  `onReceivedSslError` proceeds only for a certificate that passes the same check against the kept CA; every other
  error cancels. The native calls (share, downloads, This phone) use the same check, with the usual host name
  check on top. This is pinning, not ignoring errors, and needs a scanned code.

## The bridge
One object, `autodoApp`, injected with `WebViewCompat.addWebMessageListener` restricted to the connected origin,
carrying `{v: 1, ...}` messages: `phone` (open This phone). The frontend shows This phone in its menu
only when the bridge answers. Adding to it bumps `v`; the frontend checks `v`.

## Passkeys
`WebSettingsCompat.setWebAuthenticationSupport(WEB_AUTHENTICATION_SUPPORT_FOR_APP)` (androidx.webkit). Android
checks the app against the RP's `/.well-known/assetlinks.json`, which the instance serves (WEB-008) with the
Play App Signing and upload certificates' fingerprints, so every household's own host name works. Whether PRF
reaches the page this way is checked on a real phone before notifications are built (plan, slice 2); if it
doesn't, password login still works, and #268's device slots come back.

## Share
The share target copies the file into the app's cache, then posts it to the existing Papers upload endpoint
(`POST /api/papers?name=`) with the WebView's cookies (CookieManager) and the connected origin as `Origin`, which
the instance's same-origin check wants. On `401` it opens the login and asks again once the page is past it. Downloads
are fetched the same way and saved to Downloads through MediaStore, since Android's DownloadManager would not
trust the instance CA. No new API.

## Tests and tracing
Kotlin unit tests of `core` (JUnit 4, synthetic certificates without keys) carry `@Spec("APP-001.a")`. `spec_trace`
learns to read those literal tags from `android/*/src/test/**/*.kt` (SPT-002.d); a Kotlin test runs in the CI job
`android`, not in the gate, so the gate checks its tags statically and counts it as run where no result is given.
The job runs `./gradlew :core:test :app:lintDebug :app:assembleDebug` and uploads the JUnit XML, the lint report
and the debug APK. WEB-008 and USR-012
are pytest tests as usual.

## Data leaving the machine
None from the instance. The app reaches only the instance's address; Google Play installs it.
