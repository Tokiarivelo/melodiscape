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


// The web build carried in the APK (16-pico-port 3.2, O6), `-Pmelodiscape.webBundle=true` after `next build` and
// `pnpm -C apps/web pico-manifest` (`make pico-apk WEB_BUNDLE=1`). Off by default: everything comes from the network.
val webBundle = providers.gradleProperty("melodiscape.webBundle").map { it.toBoolean() }.getOrElse(false)
val webDir = rootProject.layout.projectDirectory.dir("../web")
val webBundleDir = layout.buildDirectory.dir("generated/webBundle")
val bundleWeb by tasks.registering(Sync::class) {
    val manifest = webDir.file("public/pico-bundle.txt").asFile
    doFirst { check(manifest.isFile) { "No $manifest: run `pnpm -C apps/web build && pnpm -C apps/web pico-manifest`" } }
    into(webBundleDir.map { it.dir("web") })
    from(webDir.dir("public")) { exclude("**/.*") }
    from(webDir.dir(".next/static")) { into("_next/static") }
}
if (webBundle) {
    android.sourceSets["main"].assets.srcDir(webBundleDir)
    // aapt's default pattern drops `<dir>_*` folders, which would lose `_next/static`: keep only the dotfile rules.
    android.androidResources.ignoreAssetsPattern = "!.svn:!.git:!.ds_store:!*.scc:.*:!CVS:!thumbs.db:!picasa.ini:!*~"
    // Already compressed formats stay stored (read without inflating); GLB deflates well, so it stays compressed.
    android.androidResources.noCompress += listOf("ktx2", "mp3", "wasm", "hdr", "jpg", "png", "webp", "gif")
    tasks.named("preBuild") { dependsOn(bundleWeb) }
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
