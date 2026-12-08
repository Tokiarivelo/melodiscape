package cloud.melodiscape.pico.web

/** The query the web app reads to drop what the PICO window already shows (caption, frame) and go transparent. */
const val EMBED_QUERY = "embed=pico"

/**
 * `url` with `embed=pico` added to its query (before any `#fragment`), once. Plain string work, so it runs in JVM
 * tests (no `android.net.Uri`).
 */
fun embedUrl(url: String): String {
    val hash = url.indexOf('#')
    val base = if (hash >= 0) url.substring(0, hash) else url
    val fragment = if (hash >= 0) url.substring(hash) else ""
    val query = base.substringAfter('?', "")
    if (query.split('&').any { it == EMBED_QUERY || it.startsWith("embed=") }) return url
    val joined = when {
        !base.contains('?') -> "$base?$EMBED_QUERY"
        base.endsWith('?') || base.endsWith('&') -> "$base$EMBED_QUERY"
        else -> "$base&$EMBED_QUERY"
    }
    return joined + fragment
}
