# constitution: the Android app, a client of your own autodo

Issue #270 (with #268 and #271). Plan: docs/server/plan.md, stage 5. ADR 0022.

## Why
The household reaches autodo on its tailnet from anywhere (WEB-006), but on a phone that means a browser tab
with no camera scan, no share target and no notifications. A native Android app that shows the household's own
autodo, and adds what a phone does best, makes autodo a phone app without a second set of screens.

## What changes
- **New capability `clients/android`** (prefix APP), code in `android/`: a Kotlin shell whose WebView loads the
  connected instance's own frontend. It connects by scanning a code or by a typed `https` address, refuses any
  certificate the phone doesn't trust unless the scanned code pinned it, keeps other sites out of the WebView,
  lets the page use passkeys, the camera and downloads, takes files and text shared to it, and has a This phone
  page. Notifications, the Play release and demo mode are later changes.
- **WEB-008** (new): the instance serves `/.well-known/assetlinks.json`, so Android lets the app use passkeys
  for the instance's own host name.
- **USR-012** (new): Your profile → Add a phone shows a code with the address a phone can reach and, for the
  instance's own certificate, its fingerprint.
- **Constitution P1 → v1.16**: a phone app is a client of the household's own instance. It talks only to that
  instance, makes no telemetry or analytics calls, and Google Play only distributes it.
- **ADR 0022** amends ADR 0004: Kotlin, Gradle and the Android SDK join the stack for `android/`; CI builds and
  tests it; Android scenarios are traced through Kotlin tests (design.md).
- **SPT-002** (modified): spec tracing reads `@Spec` tags from the app's Kotlin tests next to pytest's.
- **GRD-004** (modified): the guardrail lint accepts the app's manifest and resources, which Android writes as XML.

## Constitution
- P1: amended as above. No new outbound host for the instance. The app reaches only the instance's address.
- P2: no real data in the app's tests; the app keeps only the address, the pinned fingerprint and CA certificate, and its settings.
- P9: this change; P12: Kotlin and the Android toolchain are added through an ADR.
- P3, P5, P14, P16: untouched. No other principle is affected.

## Scenarios
Added: APP-001.a–e, APP-002.a–b, APP-003.a, APP-004.a, APP-005.a–b, APP-006.a–c, APP-007.a, WEB-008.a–b,
USR-012.a–c, SPT-002.d, GRD-004.d. Modified: SPT-002 (spec tracing reads Kotlin tests too), GRD-004 (the
Android app's own XML is not a data file). Removed: none.

## Outbound hosts and LLM egress
None for the instance. The app talks only to the instance's own address.
