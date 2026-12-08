import java.util.Base64

plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
    alias(libs.plugins.compose.compiler)
}

// Release signing from the environment only (CI secrets, docs/github-secrets-config.md § PICO app): the keystore as
// base64, its password, the key alias and password. Never a file in git; without them the release build is unsigned
// and the debug build is unaffected.
val keystoreBase64: String? = providers.environmentVariable("PICO_KEYSTORE_BASE64").orNull?.trim()?.takeIf { it.isNotEmpty() }

android {
    namespace = "cloud.melodiscape.pico"
    compileSdk = 35

    defaultConfig {
        applicationId = "cloud.melodiscape.pico"
        minSdk = 35
        targetSdk = 35
        versionCode = 1
        versionName = "1.0"

        // The web app the window opens: `-Pmelodiscape.webUrl=http://10.0.2.2:3001` for a dev server on the host.
        val webUrl = providers.gradleProperty("melodiscape.webUrl").getOrElse("https://melodiscape.cloud")
        buildConfigField("String", "WEB_URL", "\"$webUrl\"")
        ndk { abiFilters.add("arm64-v8a") }
    }

    signingConfigs {
        if (keystoreBase64 != null) {
            create("release") {
                val file = layout.buildDirectory.file("signing/release.jks").get().asFile
                file.parentFile.mkdirs()
                file.writeBytes(Base64.getMimeDecoder().decode(keystoreBase64))
                storeFile = file
                storePassword = providers.environmentVariable("PICO_KEYSTORE_PASSWORD").orNull
                keyAlias = providers.environmentVariable("PICO_KEY_ALIAS").orNull
                keyPassword = providers.environmentVariable("PICO_KEY_PASSWORD").orNull
            }
        }
    }

    buildTypes {
        release {
            signingConfig = signingConfigs.findByName("release")
            isMinifyEnabled = false
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_11
        targetCompatibility = JavaVersion.VERSION_11
    }
    kotlinOptions {
        jvmTarget = "11"
    }
    buildFeatures {
        compose = true
        buildConfig = true
    }
    // WebView setup and navigation policy, shared with the stock-Android probe (`webprobe`).
    sourceSets["main"].java.srcDir("../web-shared/src/main/java")
}

dependencies {
    implementation(libs.androidx.core.ktx)
    implementation(platform(libs.spatial.bom))
    implementation(libs.spatial.core)
    implementation(libs.spatial.ui.platform)
    implementation(libs.spatial.ui.foundation)
    implementation(libs.spatial.ui.design)
    implementation(libs.spatial.ui.sense)
    implementation(libs.spatial.ui.tracking)
    implementation(libs.androidx.ui.tooling)
    implementation(libs.androidx.annotation)
    implementation(libs.androidx.appcompat)
    testImplementation(libs.junit)
    debugImplementation(libs.androidx.ui.tooling.preview)
}

configurations.all {
    resolutionStrategy {
        exclude("androidx.compose.ui", "ui")
        exclude("androidx.compose.ui", "ui-graphics")
        exclude("androidx.compose.ui", "ui-text")
        exclude("androidx.compose.foundation", "foundation")
    }
}
