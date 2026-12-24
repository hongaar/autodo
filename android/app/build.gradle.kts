// The Android shell around the household's own autodo (ADR 0022): a WebView on the connected instance, Connect,
// Out of reach, Put this in Papers? and This phone. The decisions live in `core`.
import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
}

android {
    namespace = "now.autodo.app"
    compileSdk = 36

    defaultConfig {
        applicationId = "now.autodo.app"
        minSdk = 29
        targetSdk = 36
        // The release's version and the code that follows from it, from CI (spec REL-023).
        versionCode = providers.gradleProperty("appVersionCode").map(String::toInt).getOrElse(1)
        versionName = providers.gradleProperty("appVersion").getOrElse("0.0.0")
    }

    // The upload key signs release builds, only where CI hands it over (android-test-build.yml). Its
    // fingerprint is in the instance's assetlinks.json, so passkeys work in a build signed with it.
    val uploadKeystore = System.getenv("ANDROID_UPLOAD_KEYSTORE_FILE")
    signingConfigs {
        if (uploadKeystore != null) {
            create("upload") {
                storeFile = file(uploadKeystore)
                storePassword = System.getenv("ANDROID_UPLOAD_KEYSTORE_PASSWORD")
                keyAlias = System.getenv("ANDROID_UPLOAD_KEY_ALIAS")
                keyPassword = System.getenv("ANDROID_UPLOAD_KEY_PASSWORD")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            if (uploadKeystore != null) signingConfig = signingConfigs.getByName("upload")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    // The screens are drawn on the JVM (Robolectric), so that a change can be looked at without a phone.
    testOptions { unitTests.isIncludeAndroidResources = true }

    lint {
        abortOnError = true
        checkDependencies = true
        // New AndroidX releases are bumped on purpose, not by lint.
        disable += setOf("GradleDependency", "NewerVersionAvailable", "AndroidGradlePluginVersion")
    }
}

kotlin {
    compilerOptions { jvmTarget.set(JvmTarget.JVM_17) }
}

dependencies {
    implementation(project(":core"))
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.appcompat)
    implementation(libs.androidx.activity)
    implementation(libs.androidx.webkit)
    implementation(libs.androidx.work)
    implementation(libs.zxing)
    testImplementation(libs.junit)
    testImplementation(libs.robolectric)
    testImplementation(libs.androidx.work.testing)
}
