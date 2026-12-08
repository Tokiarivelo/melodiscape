package cloud.melodiscape.pico.web

import android.annotation.SuppressLint
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.util.Log
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.viewinterop.AndroidView
import cloud.melodiscape.pico.BuildConfig
import cloud.melodiscape.pico.R

private const val TAG = "MelodiscapeWeb"

/**
 * The Melodiscape web app (library, player, 3D world) in a spatial window. The world renders with WebGL inside the
 * WebView and the song plays through its `AudioContext`, so the audio clock stays the only time source.
 */
@Composable
fun WebAppWindow(url: String, modifier: Modifier = Modifier) {
    val policy = NavigationPolicy(url)
    AndroidView(
        factory = { context -> createWebView(context, policy).apply { loadUrl(url) } },
        modifier = modifier.fillMaxSize(),
        onRelease = { view ->
            // Closing the window stops the song and frees the WebGL context.
            view.stopLoading()
            view.onPause()
            view.destroy()
        },
    )
}

@SuppressLint("SetJavaScriptEnabled")
private fun createWebView(context: Context, policy: NavigationPolicy): WebView {
    WebView.setWebContentsDebuggingEnabled(BuildConfig.DEBUG)
    return WebView(context).apply {
        setBackgroundColor(Color.TRANSPARENT)
        settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true // drafts, render quality, theme
            mediaPlaybackRequiresUserGesture = false // the player starts the song after "Play" in the page
            mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            allowFileAccess = false
            allowContentAccess = false
        }
        webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                val target = request.url.toString()
                return when (policy.destinationOf(target)) {
                    Destination.IN_APP -> false
                    Destination.EXTERNAL -> {
                        openExternally(view.context, request.url)
                        true
                    }
                    Destination.BLOCKED -> {
                        Log.w(TAG, "blocked navigation to a non-http(s) URL")
                        true
                    }
                }
            }

            override fun onReceivedError(view: WebView, request: WebResourceRequest, error: WebResourceError) {
                if (!request.isForMainFrame) return
                Log.e(TAG, "main frame failed: ${error.errorCode} ${error.description}")
                Toast.makeText(view.context, R.string.web_failed, Toast.LENGTH_LONG).show()
            }
        }
    }
}

private fun openExternally(context: Context, uri: Uri) {
    val intent = Intent(Intent.ACTION_VIEW, uri).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
    runCatching { context.startActivity(intent) }.onFailure { Log.w(TAG, "no app to open an external link", it) }
}
