package now.autodo.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class OriginsTest {
    private val home = "https://autodo.example-tailnet.ts.net"

    @Spec("APP-002.a")
    @Test
    fun `a link to another site opens in the browser`() {
        assertTrue(Origins.staysInApp(home, "$home/papers?year=2026"))
        assertTrue(Origins.staysInApp(home, "https://autodo.example-tailnet.ts.net:443/"))
        assertFalse(Origins.staysInApp(home, "https://example.com/help"))
        assertFalse(Origins.staysInApp(home, "http://autodo.example-tailnet.ts.net/"))
        assertFalse(Origins.staysInApp(home, "https://autodo.example-tailnet.ts.net.example.com/"))
    }

    @Spec("APP-002.b")
    @Test
    fun `only the connected origin gets the bridge`() {
        assertEquals(setOf(home), Origins.bridgeRules(home))
        assertEquals(Bridge.Message.Phone, Bridge.parse("""{"v":1,"type":"phone"}"""))
        assertNull(Bridge.parse("""{"v":2,"type":"phone"}"""))
        assertNull(Bridge.parse("""{"type":"phone"}"""))
        assertNull(Bridge.parse("""{"v":1,"type":"steal"}"""))
    }
}
