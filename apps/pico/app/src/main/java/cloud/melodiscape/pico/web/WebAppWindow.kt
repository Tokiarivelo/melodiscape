package cloud.melodiscape.pico.web

import android.webkit.WebView
import android.widget.Toast
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.viewinterop.AndroidView
import cloud.melodiscape.pico.BuildConfig
import cloud.melodiscape.pico.R

/**
 * The Melodiscape web app (library, player, 3D world) in a spatial window. The world renders with WebGL inside the
 * WebView and the song plays through its `AudioContext`, so the audio clock stays the only time source. The WebView
 * setup is shared with the stock-Android probe (`web-shared/…/WebViewSetup.kt`).
 */
@Composable
fun WebAppWindow(url: String, modifier: Modifier = Modifier) {
    val policy = NavigationPolicy(url)
    AndroidView(
        factory = { context ->
            WebView(context).apply {
                configureWebView(this, policy, BuildConfig.DEBUG, BundledWeb.load(context.assets, url)) {
                    Toast.makeText(context, R.string.web_failed, Toast.LENGTH_LONG).show()
                }
                loadUrl(url)
            }
        },
        modifier = modifier.fillMaxSize(),
        onRelease = ::releaseWebView,
    )
}
