package cloud.melodiscape.pico

import cloud.melodiscape.pico.web.WebAppWindow
import cloud.melodiscape.pico.web.embedUrl
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.foundation.dsl.DefaultWindowContainer
import com.pico.spatial.ui.foundation.dsl.SpatialAppScope

/** One planar window with the web app; the diorama and extra windows come in later phases (spec 16). */
fun mainApp(scope: SpatialAppScope) =
    with(scope) {
        DefaultWindowContainer {
            PicoTheme {
                WebAppWindow(embedUrl(BuildConfig.WEB_URL)) // the web app drops what the window already shows
            }
        }
    }
