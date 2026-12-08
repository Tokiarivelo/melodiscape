// Stock-Android probe of the WebView shell (16-pico-port task 2.5): the same `configureWebView` and `NavigationPolicy`
// as the PICO app, in a plain activity that starts on any Android emulator (the Spatial APK needs the PICO runtime and
// arm64). Functional checks only; its fps says nothing about a headset. Not shipped.
plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
}

android {
    namespace = "cloud.melodiscape.pico.webprobe"
    compileSdk = 35

    defaultConfig {
        applicationId = "cloud.melodiscape.pico.webprobe"
        minSdk = 29
        targetSdk = 35
        versionCode = 1
        versionName = "1.0"
        // Default page; `adb shell am start … --es url <url>` opens another one.
        val webUrl = providers.gradleProperty("melodiscape.webUrl").getOrElse("http://10.0.2.2:3001")
        buildConfigField("String", "WEB_URL", "\"$webUrl\"")
        ndk { abiFilters.addAll(listOf("x86_64", "arm64-v8a")) }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_11
        targetCompatibility = JavaVersion.VERSION_11
    }
    kotlinOptions {
        jvmTarget = "11"
    }
    buildFeatures {
        buildConfig = true
    }
    sourceSets["main"].java.srcDir("../web-shared/src/main/java")
}
