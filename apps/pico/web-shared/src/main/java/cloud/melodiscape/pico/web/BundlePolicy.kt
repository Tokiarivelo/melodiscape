package cloud.melodiscape.pico.web

import java.net.URI

/** Where the bundled web files live inside the APK's assets, and the manifest's name (APK and server alike). */
const val BUNDLE_ASSET_DIR = "web"
const val BUNDLE_MANIFEST = "pico-bundle.txt"

/** Paths whose names carry their content hash (Next's build output): safe to serve before the server manifest is known. */
private const val HASHED_PREFIX = "/_next/static/"

/**
 * Reads `pico-bundle.txt` (`apps/web/scripts/pico-bundle-manifest.mjs`): one `<sha256> <path>` line per file. Lines that
 * are not a 64-hex hash followed by an absolute path are skipped.
 */
fun parseBundleManifest(text: String): Map<String, String> =
    text.lineSequence()
        .map { it.trim() }
        .mapNotNull { line ->
            val space = line.indexOf(' ')
            if (space != 64) return@mapNotNull null
            val hash = line.substring(0, space).lowercase()
            val path = line.substring(space + 1).trim()
            if (!hash.all { it in '0'..'9' || it in 'a'..'f' } || !path.startsWith("/")) null else path to hash
        }
        .toMap()

/**
 * Decides which requests of the web app the APK answers from its own copy of the web build (task 3.2, O6: the heavy
 * chunks, models and the demo song need no network). Pure, so it is tested on the JVM.
 *
 * Only GET requests of the app's own origin without a query are candidates, and only for files the APK carries.
 * A file is served when the server's manifest has the same hash; before that manifest is known (or when it cannot be
 * fetched) only content-hashed `/_next/static/` files are, because their names change with their content.
 */
class BundlePolicy(appUrl: String, private val local: Map<String, String>) {
    private val navigation = NavigationPolicy(appUrl)

    /** The bundled path a request asks for, or null when the APK has nothing to offer for it. */
    fun candidate(url: String, method: String): String? {
        if (!method.equals("GET", ignoreCase = true)) return null
        if (navigation.destinationOf(url) != Destination.IN_APP) return null
        val uri = runCatching { URI(url.trim()) }.getOrNull() ?: return null
        if (uri.rawQuery != null) return null
        val path = uri.path ?: return null
        return path.takeIf { it in local }
    }

    /** Needs the server manifest before deciding: a file whose name does not change with its content. */
    fun needsServerManifest(path: String): Boolean = !path.startsWith(HASHED_PREFIX)

    /** Serve [path] from the APK, given the server manifest (null: not known). */
    fun serve(path: String, server: Map<String, String>?): Boolean {
        val mine = local[path] ?: return false
        return if (server == null) !needsServerManifest(path) else server[path] == mine
    }
}

/** Content type of a bundled file, from its extension. */
fun mimeTypeOf(path: String): String =
    when (path.substringAfterLast('.', "").lowercase()) {
        "js", "mjs" -> "text/javascript"
        "css" -> "text/css"
        "json", "map" -> "application/json"
        "txt", "md" -> "text/plain"
        "html" -> "text/html"
        "glb" -> "model/gltf-binary"
        "ktx2" -> "image/ktx2"
        "wasm" -> "application/wasm"
        "mp3" -> "audio/mpeg"
        "png" -> "image/png"
        "jpg", "jpeg" -> "image/jpeg"
        "gif" -> "image/gif"
        "webp" -> "image/webp"
        "svg" -> "image/svg+xml"
        "ico" -> "image/x-icon"
        "woff2" -> "font/woff2"
        else -> "application/octet-stream"
    }

/** Text content types get a charset; binary ones none. */
fun encodingOf(mime: String): String? =
    if (mime.startsWith("text/") || mime == "application/json" || mime == "image/svg+xml") "utf-8" else null
