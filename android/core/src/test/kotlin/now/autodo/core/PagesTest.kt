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
}
