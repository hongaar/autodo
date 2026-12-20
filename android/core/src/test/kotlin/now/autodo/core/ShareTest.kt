package now.autodo.core

import org.junit.Assert.assertEquals
import org.junit.Test

class ShareTest {
    private val home = "https://autodo.example-tailnet.ts.net"

    @Spec("APP-006.a")
    @Test
    fun `a shared PDF goes to the Papers Inbox`() {
        assertEquals(Share.Kind.PAPER, Share.kind("application/pdf"))
        assertEquals(Share.Kind.PAPER, Share.kind("image/jpeg"))
        assertEquals(Share.Kind.NONE, Share.kind("application/zip"))
        assertEquals("$home/api/papers?name=scan-0412.pdf", Share.uploadAddress(home, "scan-0412.pdf"))
    }

    @Spec("APP-006.b")
    @Test
    fun `logged out, the login comes first`() {
        assertEquals("$home/login", Share.loginAddress(home))
    }

    @Spec("APP-006.c")
    @Test
    fun `shared text opens Find or ask`() {
        assertEquals(Share.Kind.TEXT, Share.kind("text/plain"))
        assertEquals("$home/find?q=parking%20permit%20renewal", Share.findAddress(home, " parking permit renewal "))
    }
}
