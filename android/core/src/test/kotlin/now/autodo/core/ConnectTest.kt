package now.autodo.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class ConnectTest {
    @Spec("APP-001.a")
    @Test
    fun `a scanned code gives the address to load`() {
        val got = Connect.fromCode("autodo://connect?u=https://autodo.example-tailnet.ts.net")
        assertEquals(Connected.To(Target("https://autodo.example-tailnet.ts.net", null)), got)
    }

    @Spec("APP-001.a", "APP-001.d")
    @Test
    fun `a code with the fingerprint of the instance's own certificate`() {
        val fp = "61ce7a2279017baf6a1750b5886811d1cf53f5e7d7bd435a85978c9e6891fdd7"
        val got = Connect.fromCode("autodo://connect?u=https://autodo-home.local&fp=$fp")
        assertEquals(Connected.To(Target("https://autodo-home.local", fp)), got)
    }

    @Spec("APP-001.b")
    @Test
    fun `not https is refused`() {
        assertEquals(Connected.Refused(Refusal.NOT_HTTPS), Connect.fromTyped("http://autodo.example.com"))
        assertEquals(Connected.Refused(Refusal.NOT_HTTPS), Connect.fromCode("autodo://connect?u=http://autodo.example.com"))
    }

    @Spec("APP-001.b")
    @Test
    fun `a typed address without a scheme is taken as https`() {
        assertEquals(Connected.To(Target("https://autodo.example.com", null)), Connect.fromTyped(" autodo.example.com/today "))
        assertEquals(Connected.To(Target("https://autodo.example.com:8443", null)), Connect.fromTyped("https://autodo.example.com:8443"))
        assertEquals(Connected.Refused(Refusal.NO_HOST), Connect.fromTyped(""))
    }

    @Spec("APP-001.a")
    @Test
    fun `other codes are refused`() {
        for (text in listOf("https://example.com", "autodo://other?u=https://a.example", "autodo://connect?u=https://a.example&fp=zz")) {
            assertEquals(Connected.Refused(Refusal.NOT_A_CODE), Connect.fromCode(text))
        }
    }

    @Spec("APP-001.e")
    @Test
    fun `a new address forgets the old one and its pin`() {
        val map = mutableMapOf<String, String>()
        val saved = Saved(object : Store {
            override fun get(key: String) = map[key]
            override fun put(values: Map<String, String?>) {
                values.forEach { (k, v) -> if (v == null) map.remove(k) else map[k] = v }
            }
        })
        saved.connect(Target("https://autodo-home.local", "ab".repeat(32)), "Q0E=")
        saved.connect(Target("https://autodo.example-tailnet.ts.net", null), null)
        assertEquals(Target("https://autodo.example-tailnet.ts.net", null), saved.target)
        assertNull(saved.ca)
        assertEquals(setOf("origin"), map.keys)
    }
}
