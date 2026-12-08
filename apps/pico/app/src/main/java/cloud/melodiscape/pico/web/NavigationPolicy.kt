package cloud.melodiscape.pico.web

import java.net.URI

/** Where a link opened inside the web app goes. */
enum class Destination { IN_APP, EXTERNAL, BLOCKED }

/**
 * Keeps the WebView on the Melodiscape web app: pages of the same origin stay in the window, other http(s) pages
 * (sign-in providers, credits, store links) open in the system browser, and any other scheme (`intent:`, `file:`,
 * `javascript:`) is blocked. Pure, so it is tested on the JVM.
 */
class NavigationPolicy(appUrl: String) {
    private val origin: Origin = requireNotNull(Origin.of(appUrl)) { "not an http(s) URL: $appUrl" }

    fun destinationOf(url: String): Destination {
        val target = Origin.of(url) ?: return Destination.BLOCKED
        return if (target == origin) Destination.IN_APP else Destination.EXTERNAL
    }

    private data class Origin(val scheme: String, val host: String, val port: Int) {
        companion object {
            fun of(url: String): Origin? {
                val uri = runCatching { URI(url.trim()) }.getOrNull() ?: return null
                val scheme = uri.scheme?.lowercase() ?: return null
                if (scheme != "https" && scheme != "http") return null
                val host = uri.host?.lowercase() ?: return null
                val port = if (uri.port != -1) uri.port else if (scheme == "https") 443 else 80
                return Origin(scheme, host, port)
            }
        }
    }
}
