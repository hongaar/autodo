package now.autodo.app

import android.util.Base64
import java.io.ByteArrayInputStream
import java.io.IOException
import java.net.URL
import java.security.KeyStore
import java.security.cert.CertificateException
import java.security.cert.CertificateFactory
import java.security.cert.X509Certificate
import javax.net.ssl.HttpsURLConnection
import javax.net.ssl.SSLContext
import javax.net.ssl.SSLHandshakeException
import javax.net.ssl.TrustManagerFactory
import javax.net.ssl.X509TrustManager
import now.autodo.core.Saved
import now.autodo.core.Target
import now.autodo.core.Trust

/** HTTPS to the connected autodo, trusting what the phone trusts or the instance CA the code pinned (APP-001). */
object Net {
    private val system: X509TrustManager by lazy {
        val factory = TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm())
        factory.init(null as KeyStore?)
        factory.trustManagers.filterIsInstance<X509TrustManager>().first()
    }

    fun certificate(der: ByteArray): X509Certificate =
        CertificateFactory.getInstance("X.509").generateCertificate(ByteArrayInputStream(der)) as X509Certificate

    /** The pinned CA certificate, when the code named one and it was fetched. */
    fun pinnedCa(saved: Saved): X509Certificate? =
        saved.ca?.let { runCatching { certificate(Base64.decode(it, Base64.NO_WRAP)) }.getOrNull() }

    /** Trusts the phone's own CAs, and else only a certificate signed by the pinned CA. The host name is checked
     * by [HttpsURLConnection]'s own verifier on top. */
    private class Pinned(private val ca: X509Certificate?, private val pinned: String?) : X509TrustManager {
        override fun checkClientTrusted(chain: Array<out X509Certificate>, authType: String) {
            throw CertificateException("no client certificates")
        }

        override fun checkServerTrusted(chain: Array<out X509Certificate>, authType: String) {
            try {
                system.checkServerTrusted(chain, authType)
            } catch (refused: CertificateException) {
                val leaf = chain.firstOrNull() ?: throw refused
                if (ca == null || pinned == null || Trust.fingerprint(ca.encoded) != pinned) throw refused
                try {
                    leaf.verify(ca.publicKey)
                    leaf.checkValidity()
                } catch (_: Exception) {
                    throw refused
                }
            }
        }

        override fun getAcceptedIssuers(): Array<X509Certificate> = system.acceptedIssuers
    }

    /** A connection to [url] on the connected autodo, with the WebView's session and the page's own origin. */
    fun open(saved: Saved, url: String, withSession: Boolean = true): HttpsURLConnection {
        val target = saved.target ?: throw IOException("not connected")
        val connection = URL(url).openConnection() as HttpsURLConnection
        val context = SSLContext.getInstance("TLS")
        context.init(null, arrayOf(Pinned(pinnedCa(saved), target.fingerprint)), null)
        connection.sslSocketFactory = context.socketFactory
        connection.connectTimeout = 10_000
        connection.readTimeout = 60_000
        connection.instanceFollowRedirects = false
        connection.setRequestProperty("Origin", target.origin)
        if (withSession) Phone.cookies(target.origin)?.let { connection.setRequestProperty("Cookie", it) }
        return connection
    }

    /** What connecting found. */
    sealed interface Checked {
        /** Connected; [caBase64] is the pinned CA when the code named a fingerprint. */
        data class Fine(val caBase64: String?) : Checked
        data object Untrusted : Checked
        data object WrongCertificate : Checked
        data object Unreachable : Checked
    }

    /**
     * Checks [target] before the app keeps it. With no fingerprint, the phone's own trust decides. With one, the
     * instance's CA certificate is fetched, its fingerprint must equal the code's, and the certificate the instance
     * showed must be signed by it; only then is anything kept (APP-001.c, APP-001.d).
     */
    fun check(target: Target): Checked {
        val pinned = target.fingerprint
        return if (pinned == null) checkTrusted(target) else checkPinned(target, pinned)
    }

    private fun checkTrusted(target: Target): Checked = try {
        val connection = URL("${target.origin}/healthz").openConnection() as HttpsURLConnection
        connection.connectTimeout = 10_000
        connection.readTimeout = 10_000
        connection.responseCode
        connection.disconnect()
        Checked.Fine(null)
    } catch (_: SSLHandshakeException) {
        Checked.Untrusted
    } catch (_: IOException) {
        Checked.Unreachable
    }

    /** Remembers the certificate the instance shows while its CA is fetched, so that it is checked once the CA
     * is known. The fetched bytes are public and are only kept after both checks pass. */
    private class Shown : X509TrustManager {
        var leaf: X509Certificate? = null
        var trustedBySystem = false

        override fun checkClientTrusted(chain: Array<out X509Certificate>, authType: String) {
            throw CertificateException("no client certificates")
        }

        override fun checkServerTrusted(chain: Array<out X509Certificate>, authType: String) {
            leaf = chain.firstOrNull() ?: throw CertificateException("no certificate")
            trustedBySystem = runCatching { system.checkServerTrusted(chain, authType) }.isSuccess
        }

        override fun getAcceptedIssuers(): Array<X509Certificate> = emptyArray()
    }

    private fun checkPinned(target: Target, pinned: String): Checked {
        val shown = Shown()
        val host = URL(target.origin).host
        val der = try {
            val connection = URL("${target.origin}/tls/autodo-ca.crt").openConnection() as HttpsURLConnection
            val context = SSLContext.getInstance("TLS")
            context.init(null, arrayOf(shown), null)
            connection.sslSocketFactory = context.socketFactory
            connection.connectTimeout = 10_000
            connection.readTimeout = 10_000
            if (connection.responseCode != 200) return Checked.WrongCertificate
            connection.inputStream.use { it.readBytes() }
        } catch (_: IOException) {
            return Checked.Unreachable
        }
        val ca = runCatching { certificate(der) }.getOrNull() ?: return Checked.WrongCertificate
        val leaf = shown.leaf ?: return Checked.WrongCertificate
        if (!Trust.accepts(host, leaf, ca, pinned)) return Checked.WrongCertificate
        return Checked.Fine(Base64.encodeToString(der, Base64.NO_WRAP))
    }
}
