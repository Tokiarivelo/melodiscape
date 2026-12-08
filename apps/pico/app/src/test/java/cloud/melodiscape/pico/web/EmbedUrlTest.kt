package cloud.melodiscape.pico.web

import org.junit.Assert.assertEquals
import org.junit.Test

class EmbedUrlTest {
    @Test
    fun addsTheEmbedQuery() {
        assertEquals("https://melodiscape.cloud?embed=pico", embedUrl("https://melodiscape.cloud"))
        assertEquals("https://melodiscape.cloud/?embed=pico", embedUrl("https://melodiscape.cloud/"))
        assertEquals("http://10.0.2.2:3001/play/demo?quality=low&embed=pico", embedUrl("http://10.0.2.2:3001/play/demo?quality=low"))
    }

    @Test
    fun keepsTheFragmentLast() {
        assertEquals("https://melodiscape.cloud/play?embed=pico#t=3", embedUrl("https://melodiscape.cloud/play#t=3"))
    }

    @Test
    fun neverAddsItTwiceOrOverridesAnExplicitChoice() {
        assertEquals("https://melodiscape.cloud/?embed=pico", embedUrl("https://melodiscape.cloud/?embed=pico"))
        assertEquals("https://melodiscape.cloud/?embed=none", embedUrl("https://melodiscape.cloud/?embed=none"))
    }
}
