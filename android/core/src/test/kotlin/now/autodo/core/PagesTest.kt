package now.autodo.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class PagesTest {
    @Spec("APP-003.a")
    @Test
    fun `a refused connection is out of reach`() {
        assertTrue(Pages.outOfReach(-6)) // ERROR_CONNECT
        assertTrue(Pages.outOfReach(-2)) // ERROR_HOST_LOOKUP
        assertTrue(Pages.outOfReach(-8)) // ERROR_TIMEOUT
        assertFalse(Pages.outOfReach(-11)) // ERROR_FAILED_SSL_HANDSHAKE: a certificate problem, not reach
    }

    @Spec("APP-004.a")
    @Test
    fun `passkeys are on for the connected page, files are off`() {
        assertTrue(Pages.WEB.passkeysForApp)
        assertTrue(Pages.WEB.javaScript)
        assertFalse(Pages.WEB.fileAccess)
        assertFalse(Pages.WEB.contentAccess)
        assertFalse(Pages.WEB.mixedContent)
    }

    @Spec("APP-005.a")
    @Test
    fun `a file field for images or PDFs offers the camera`() {
        assertTrue(Pages.offersCamera(listOf("image/jpeg,image/png,application/pdf")))
        assertTrue(Pages.offersCamera(listOf("")))
        assertTrue(Pages.offersCamera(emptyList()))
        assertFalse(Pages.offersCamera(listOf("text/csv")))
    }

    @Spec("APP-005.b")
    @Test
    fun `a download keeps the name the instance gives`() {
        assertEquals(
            "2026-12-07 Parking permit.pdf",
            Pages.downloadName("attachment; filename*=UTF-8''2026-12-07%20Parking%20permit.pdf", "https://a.example/api/x"),
        )
        assertEquals("autodo-ca.crt", Pages.downloadName("attachment; filename=\"autodo-ca.crt\"", "https://a.example/tls/x"))
        assertEquals("report.pdf", Pages.downloadName(null, "https://a.example/files/report.pdf?x=1"))
        assertEquals("_etc_passwd", Pages.downloadName("attachment; filename=\"../etc/passwd\"".replace("..", ""), "https://a.example/"))
    }

    @Spec("APP-005.c")
    @Test
    fun `a paper opens in the phone's own app, anything to save is saved`() {
        val home = "https://autodo.example-tailnet.ts.net"
        assertTrue(Pages.isPaper(home, "$home/api/papers/42/file"))
        assertFalse(Pages.isPaper(home, "$home/papers?paper=42"))
        assertFalse(Pages.isPaper(home, "https://example.com/api/papers/42/file"))
        assertTrue(Pages.opens("inline; filename*=UTF-8''bill.pdf"))
        assertTrue(Pages.opens("inline"))
        assertFalse(Pages.opens("attachment; filename*=UTF-8''page.html"))
        assertFalse(Pages.opens(null))
        assertEquals("file.pdf", Pages.withExtension("file", "application/pdf"))
        assertEquals("Bill 1.2.2026.pdf", Pages.withExtension("Bill 1.2.2026.pdf", "application/pdf"))
        assertEquals("bill", Pages.withExtension("bill", "application/x-unknown"))
    }
}
