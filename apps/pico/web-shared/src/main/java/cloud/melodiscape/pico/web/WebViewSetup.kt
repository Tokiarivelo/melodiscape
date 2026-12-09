package cloud.melodiscape.pico.web

import android.annotation.SuppressLint
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.util.Log
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient

private const val TAG = "MelodiscapeWeb"

/**
 * The one WebView setup of the Melodiscape shells: the PICO app (`WebAppWindow`) and the stock-Android probe
 * (`webprobe`) both call it, so what the probe proves holds for the app. WebGL, `AudioContext` and DOM storage on,
 * transparent background, no file or content access, navigation through [NavigationPolicy] (requirement 3).
 * `debug` enables remote debugging (`chrome://inspect`); `onMainFrameError` gets the error of the page itself.
 * `bundle`, when the APK carries the web build, answers the requests it can from the APK (task 3.2, [BundledWeb]).
 */
@SuppressLint("SetJavaScriptEnabled")
fun configureWebView(
    view: WebView,
    policy: NavigationPolicy,
    debug: Boolean,
    bundle: BundledWeb? = null,
    onMainFrameError: (String) -> Unit,
) {
    WebView.setWebContentsDebuggingEnabled(debug)
    view.setBackgroundColor(Color.TRANSPARENT)
    view.settings.apply {
        javaScriptEnabled = true
        domStorageEnabled = true // drafts, render quality, theme
        mediaPlaybackRequiresUserGesture = false // the player starts the song after "Play" in the page
        mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
        allowFileAccess = false
        allowContentAccess = false
    }
    view.webViewClient = object : WebViewClient() {
        override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
            return when (policy.destinationOf(request.url.toString())) {
                Destination.IN_APP -> false
                Destination.EXTERNAL -> {
                    Log.i(TAG, "external link opened in the system browser")
                    openExternally(view.context, request.url)
                    true
                }
                Destination.BLOCKED -> {
                    Log.w(TAG, "blocked navigation to a non-http(s) URL")
                    true
                }
            }
        }

        override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse? =
            bundle?.intercept(request)

        override fun onReceivedError(view: WebView, request: WebResourceRequest, error: WebResourceError) {
            if (!request.isForMainFrame) return
            val message = "${error.errorCode} ${error.description}"
            Log.e(TAG, "main frame failed: $message")
            onMainFrameError(message)
        }
    }
}

/** Closing the window: stops the song and frees the WebGL context (requirement 2). */
fun releaseWebView(view: WebView) {
    view.stopLoading()
    view.onPause()
    view.destroy()
}

private fun openExternally(context: Context, uri: Uri) {
    val intent = Intent(Intent.ACTION_VIEW, uri).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
    runCatching { context.startActivity(intent) }.onFailure { Log.w(TAG, "no app to open an external link", it) }
}
