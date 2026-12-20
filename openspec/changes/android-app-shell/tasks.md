## 1. Constitution and ADR
- [ ] 1.1 Constitution P1 v1.16: phone app as a client of the household's own instance, no telemetry, Play only distributes
- [ ] 1.2 ADR 0022 (amends ADR 0004): Kotlin, Gradle, Android SDK for `android/`; capability row `clients/android` APP in docs/capabilities.md

## 2. Instance side
- [ ] 2.1 Test WEB-008.a, WEB-008.b; serve `/.well-known/assetlinks.json`
- [ ] 2.2 Test USR-012.a, USR-012.b, USR-012.c; Add a phone in Your profile with the code; gallery and prototype
- [ ] 2.3 This phone in the menu when the app's bridge answers

## 3. The app
- [ ] 3.1 `android/` Gradle project, Kotlin, minSdk 29, targetSdk 36; CI job `android` (lint, test, debug APK)
- [ ] 3.2 Test GRD-004.d; the guardrail lint accepts the app's own XML. Test SPT-002.d; spec_trace reads `@Spec` tags from Kotlin tests
- [ ] 3.3 Tests APP-001.a–e; Connect, scan, type, pinning
- [ ] 3.4 Tests APP-002.a–b; origin lock, bridge
- [ ] 3.5 Test APP-003.a; Out of reach
- [ ] 3.6 Test APP-004.a; passkeys in the WebView
- [ ] 3.7 Tests APP-005.a–b; camera in file fields, downloads
- [ ] 3.8 Tests APP-006.a–c; share target
- [ ] 3.9 Test APP-007.a; This phone

## 4. Gate
- [ ] 4.1 `uv run python -m tools.gate` passes, and the `android` CI job is green
