package cloud.melodiscape.pico.web

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class NavigationPolicyTest {
    private val policy = NavigationPolicy("https://melodiscape.cloud")

    @Test
    fun sameOriginPagesStayInTheWindow() {
        for (url in listOf(
            "https://melodiscape.cloud/",
            "https://melodiscape.cloud/play?song=demo#t=3",
            "HTTPS://Melodiscape.Cloud/templates",
            "https://melodiscape.cloud:443/maps",
        )) assertEquals(url, Destination.IN_APP, policy.destinationOf(url))
    }

    @Test
    fun otherOriginsOpenInTheBrowser() {
        for (url in listOf(
            "https://accounts.google.com/o/oauth2/auth",
            "http://melodiscape.cloud/", // another scheme is another origin
            "https://melodiscape.cloud:8443/",
            "https://evil.melodiscape.cloud.example.com/",
        )) assertEquals(url, Destination.EXTERNAL, policy.destinationOf(url))
    }

    @Test
    fun otherSchemesAreBlocked() {
        for (url in listOf(
            "javascript:alert(1)",
            "intent://scan/#Intent;scheme=zxing;end",
            "file:///sdcard/secret.txt",
            "content://contacts/people",
            "not a url",
            "",
        )) assertEquals(url, Destination.BLOCKED, policy.destinationOf(url))
    }

    @Test
    fun aLocalDevServerIsItsOwnOrigin() {
        val dev = NavigationPolicy("http://10.0.2.2:3001")
        assertEquals(Destination.IN_APP, dev.destinationOf("http://10.0.2.2:3001/play"))
        assertEquals(Destination.EXTERNAL, dev.destinationOf("https://melodiscape.cloud/"))
    }

    @Test
    fun theAppUrlMustBeHttp() {
        assertThrows(IllegalArgumentException::class.java) { NavigationPolicy("file:///android_asset/index.html") }
    }
}
