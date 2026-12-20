package now.autodo.core

import java.security.cert.CertificateFactory
import java.security.cert.X509Certificate
import java.util.Date
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class TrustTest {
    private fun cert(name: String): X509Certificate =
        javaClass.getResourceAsStream("/certs/$name")!!.use {
            CertificateFactory.getInstance("X.509").generateCertificate(it) as X509Certificate
        }

    private val ca = cert("ca.crt")
    private val server = cert("server.crt")
    private val strangerCa = cert("stranger-ca.crt")
    private val stranger = cert("stranger-server.crt")
    private val pinned = Trust.fingerprint(ca.encoded)
    private val now = Date(1_798_761_600_000) // 2027-01-01

    @Spec("APP-001.c")
    @Test
    fun `without a pin an untrusted certificate is refused`() {
        assertFalse(Trust.accepts("autodo-home.local", server, null, null, now))
        assertFalse(Trust.accepts("autodo-home.local", server, ca, null, now))
    }

    @Spec("APP-001.d")
    @Test
    fun `the pinned CA's certificate is accepted, any other is not`() {
        assertTrue(Trust.accepts("autodo-home.local", server, ca, pinned, now))
        assertFalse(Trust.accepts("autodo-home.local", stranger, ca, pinned, now))
        assertFalse(Trust.accepts("autodo-home.local", stranger, strangerCa, pinned, now))
        assertFalse(Trust.accepts("other.local", server, ca, pinned, now))
        assertFalse(Trust.accepts("autodo-home.local", server, ca, pinned, Date(2_200_000_000_000)))
    }
}
