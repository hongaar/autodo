// The autodo app for Android (ADR 0022): `core` is plain Kotlin with the logic and its tests, `app` the Android
// shell around the household's own autodo.
plugins {
    alias(libs.plugins.android.application) apply false
    alias(libs.plugins.kotlin.android) apply false
    alias(libs.plugins.kotlin.jvm) apply false
}
