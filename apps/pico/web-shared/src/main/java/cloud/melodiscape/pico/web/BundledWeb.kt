package cloud.melodiscape.pico.web

import android.content.res.AssetManager
import android.util.Log
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URI
import java.net.URL
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import java.util.concurrent.atomic.AtomicLong
import kotlin.concurrent.thread

private const val TAG = "MelodiscapeBundle"
private const val MANIFEST_TIMEOUT_MS = 4_000
/** How long a request for a non-hashed file waits for the server manifest before going to the network. */
private const val MANIFEST_WAIT_MS = 4_500L

/**
 * The web build carried in the APK (`assets/web/`, made by Gradle with `-Pmelodiscape.webBundle`), served to the WebView
 * on the app's own origin through `shouldInterceptRequest` ([BundlePolicy] decides what). The server's
 * `pico-bundle.txt` is fetched once, in the background, as the page starts loading; nothing blocks the main thread.
 */
class BundledWeb private constructor(private val assets: AssetManager, private val policy: BundlePolicy, appUrl: String) {
    @Volatile private var server: Map<String, String>? = null
    private val manifestDone = CountDownLatch(1)
    private val served = AtomicInteger()
    private val servedBytes = AtomicLong()

    init {
        thread(name = "pico-bundle-manifest", isDaemon = true) {
            server = runCatching { URI(appUrl).let { fetch("${it.scheme}://${it.rawAuthority}/$BUNDLE_MANIFEST") } }
                .onFailure { Log.w(TAG, "server manifest unavailable, only hashed chunks come from the APK: ${it.message}") }
                .getOrNull()
                ?.let(::parseBundleManifest)
            manifestDone.countDown()
        }
    }

    /** Called on a WebView worker thread: the bundled response, or null to let the network answer. */
    fun intercept(request: WebResourceRequest): WebResourceResponse? {
        val path = policy.candidate(request.url.toString(), request.method) ?: return null
        if (policy.needsServerManifest(path)) manifestDone.await(MANIFEST_WAIT_MS, TimeUnit.MILLISECONDS)
        if (!policy.serve(path, server)) return null
        val stream = try {
            assets.open("$BUNDLE_ASSET_DIR$path", AssetManager.ACCESS_STREAMING)
        } catch (e: IOException) {
            Log.w(TAG, "bundled file missing: $path")
            return null
        }
        val mime = mimeTypeOf(path)
        val size = runCatching { assets.openFd("$BUNDLE_ASSET_DIR$path").use { it.length } }.getOrDefault(-1L)
        val count = served.incrementAndGet()
        val total = if (size > 0) servedBytes.addAndGet(size) else servedBytes.get()
        Log.i(TAG, "served from the APK: $path (#$count, ${total / 1024} KiB so far)")
        val headers = mutableMapOf("Cache-Control" to "no-cache")
        if (size > 0) headers["Content-Length"] = size.toString()
        return WebResourceResponse(mime, encodingOf(mime), 200, "OK", headers, stream)
    }

    private fun fetch(url: String): String {
        val connection = URL(url).openConnection() as HttpURLConnection
        connection.connectTimeout = MANIFEST_TIMEOUT_MS
        connection.readTimeout = MANIFEST_TIMEOUT_MS
        connection.setRequestProperty("Cache-Control", "no-cache")
        try {
            if (connection.responseCode != HttpURLConnection.HTTP_OK) throw IOException("HTTP ${connection.responseCode}")
            return connection.inputStream.bufferedReader().use { it.readText() }
        } finally {
            connection.disconnect()
        }
    }

    companion object {
        /** The APK's bundle, or null when the build carries none (the default: everything comes from the network). */
        fun load(assets: AssetManager, appUrl: String): BundledWeb? {
            val text = runCatching { assets.open("$BUNDLE_ASSET_DIR/$BUNDLE_MANIFEST").bufferedReader().use { it.readText() } }
                .getOrNull() ?: return null
            val local = parseBundleManifest(text)
            if (local.isEmpty()) return null
            Log.i(TAG, "web bundle in the APK: ${local.size} files")
            return BundledWeb(assets, BundlePolicy(appUrl, local), appUrl)
        }
    }
}
