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
