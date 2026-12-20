package now.autodo.core

import java.security.MessageDigest
import java.security.cert.X509Certificate
import java.util.Date

/** Pinning the instance's own certificate authority, never ignoring a certificate error (APP-001.c, APP-001.d). */
object Trust {
    /** SHA-256 of a certificate's DER encoding, as lowercase hex without separators. */
    fun fingerprint(der: ByteArray): String =
        MessageDigest.getInstance("SHA-256").digest(der).joinToString("") { "%02x".format(it) }

    /**
     * Whether a certificate the phone itself doesn't trust may still be used for [host]: only when [ca] is the
     * certificate whose fingerprint the scanned code [pinned], [leaf] is signed by it, valid now and names [host].
     */
    fun accepts(host: String, leaf: X509Certificate, ca: X509Certificate?, pinned: String?, now: Date = Date()): Boolean {
        if (ca == null || pinned == null) return false
        if (fingerprint(ca.encoded) != pinned.lowercase()) return false
        val signed = runCatching { leaf.verify(ca.publicKey) }.isSuccess
        val valid = runCatching { leaf.checkValidity(now) }.isSuccess
        return signed && valid && names(leaf, host)
    }

    private fun names(leaf: X509Certificate, host: String): Boolean {
        val wanted = host.lowercase()
        val dns = leaf.subjectAlternativeNames.orEmpty().filter { it[0] == 2 }.map { (it[1] as String).lowercase() }
        return dns.any { it == wanted || (it.startsWith("*.") && wanted.endsWith(it.substring(1)) && wanted.count { c -> c == '.' } == it.count { c -> c == '.' }) }
    }
}
