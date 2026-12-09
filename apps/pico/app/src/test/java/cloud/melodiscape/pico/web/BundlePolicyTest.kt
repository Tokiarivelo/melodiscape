package cloud.melodiscape.pico.web

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class BundlePolicyTest {
    private val a = "a".repeat(64)
    private val b = "b".repeat(64)
    private val local = mapOf(
        "/_next/static/chunks/main-1f2e.js" to a,
        "/_next/static/chunks/app/(shell)/editor/page-9c.js" to a,
        "/models/house.glb" to a,
        "/demo/neon-nocturne.mp3" to b,
    )
    private val policy = BundlePolicy("https://melodiscape.cloud/?embed=pico", local)

    @Test
    fun `parses sha256 lines and skips the rest`() {
        val text = "$a /models/house.glb\n\nnot a line\n${"z".repeat(64)} /bad.js\n$b relative.js\n  $b /demo/x.mp3  \n"
        assertEquals(mapOf("/models/house.glb" to a, "/demo/x.mp3" to b), parseBundleManifest(text))
    }

    @Test
    fun `only same-origin GET without a query for a bundled file is a candidate`() {
        assertEquals("/models/house.glb", policy.candidate("https://melodiscape.cloud/models/house.glb", "GET"))
        assertNull(policy.candidate("https://melodiscape.cloud/models/house.glb", "POST"))
        assertNull(policy.candidate("https://melodiscape.cloud/models/house.glb?v=2", "GET"))
        assertNull(policy.candidate("https://cdn.example.com/models/house.glb", "GET"))
        assertNull(policy.candidate("http://melodiscape.cloud/models/house.glb", "GET"))
        assertNull(policy.candidate("https://melodiscape.cloud/models/tower.glb", "GET"))
        assertNull(policy.candidate("https://melodiscape.cloud/api/projects", "GET"))
    }

    @Test
    fun `percent-encoded chunk paths match the file names`() {
        assertEquals(
            "/_next/static/chunks/app/(shell)/editor/page-9c.js",
            policy.candidate("https://melodiscape.cloud/_next/static/chunks/app/%28shell%29/editor/page-9c.js", "GET"),
        )
    }

    @Test
    fun `hashed chunks are served before the server manifest is known`() {
        assertFalse(policy.needsServerManifest("/_next/static/chunks/main-1f2e.js"))
        assertTrue(policy.serve("/_next/static/chunks/main-1f2e.js", null))
    }

    @Test
    fun `other files wait for the server manifest and must match it`() {
        assertTrue(policy.needsServerManifest("/models/house.glb"))
        assertFalse(policy.serve("/models/house.glb", null))
        assertTrue(policy.serve("/models/house.glb", mapOf("/models/house.glb" to a)))
        assertFalse(policy.serve("/models/house.glb", mapOf("/models/house.glb" to b))) // redeployed: new model
        assertFalse(policy.serve("/models/house.glb", emptyMap()))
    }

    @Test
    fun `a chunk that differs on the server is not served`() {
        assertFalse(policy.serve("/_next/static/chunks/main-1f2e.js", mapOf("/_next/static/chunks/main-1f2e.js" to b)))
    }

    @Test
    fun `content types`() {
        assertEquals("text/javascript", mimeTypeOf("/_next/static/chunks/a.js"))
        assertEquals("model/gltf-binary", mimeTypeOf("/models/house.glb"))
        assertEquals("image/ktx2", mimeTypeOf("/ground/x.KTX2"))
        assertEquals("audio/mpeg", mimeTypeOf("/demo/song.mp3"))
        assertEquals("application/octet-stream", mimeTypeOf("/env/sky.hdr"))
        assertEquals("utf-8", encodingOf("text/css"))
        assertNull(encodingOf("model/gltf-binary"))
    }
}
