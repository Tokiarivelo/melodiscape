package cloud.melodiscape.pico.webprobe

import android.app.Activity
import android.graphics.Color
import android.os.Bundle
import android.util.Log
import android.webkit.WebView
import cloud.melodiscape.pico.web.NavigationPolicy
import cloud.melodiscape.pico.web.BundledWeb
import cloud.melodiscape.pico.web.configureWebView
import cloud.melodiscape.pico.web.embedUrl
import cloud.melodiscape.pico.web.releaseWebView

/**
 * One WebView filling the screen, set up exactly as the PICO app's window. A magenta window background shows through
 * wherever the page is transparent (the embed check of task 2.6). `--es url <url>` picks the page.
 */
class ProbeActivity : Activity() {
    private var web: WebView? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.decorView.setBackgroundColor(Color.MAGENTA)
        val url = embedUrl(intent.getStringExtra("url") ?: BuildConfig.WEB_URL) // as the PICO app opens it
        Log.i(TAG, "probe opens $url")
        web = WebView(this).also { view ->
            configureWebView(view, NavigationPolicy(url), BuildConfig.DEBUG, BundledWeb.load(assets, url)) { Log.e(TAG, "page failed: $it") }
            setContentView(view)
            view.loadUrl(url)
        }
    }

    override fun onDestroy() {
        web?.let(::releaseWebView)
        web = null
        super.onDestroy()
    }

    private companion object {
        const val TAG = "MelodiscapeProbe"
    }
}
