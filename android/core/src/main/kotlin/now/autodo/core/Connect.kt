package now.autodo.core

import java.net.URI
import java.net.URLDecoder

/** Where the app connects: an `https` origin, and the instance CA's fingerprint when the Add a phone code named one
 * (APP-001). */
data class Target(val origin: String, val fingerprint: String?)

/** Why an address or a code was refused (APP-001.b). */
enum class Refusal { NOT_A_CODE, NOT_HTTPS, NO_HOST }

sealed interface Connected {
    data class To(val target: Target) : Connected
    data class Refused(val why: Refusal) : Connected
}

object Connect {
    private val FINGERPRINT = Regex("^[0-9a-f]{64}$")

    /** Reads `autodo://connect?u=<address>&fp=<sha256 hex>` from the code autodo shows under Add a phone
     * (USR-012). */
    fun fromCode(text: String): Connected {
        val uri = runCatching { URI(text.trim()) }.getOrNull()
        if (uri == null || uri.scheme != "autodo" || uri.schemeSpecificPart?.startsWith("//connect") != true) {
            return Connected.Refused(Refusal.NOT_A_CODE)
        }
        val query = uri.rawQuery ?: return Connected.Refused(Refusal.NOT_A_CODE)
        val params = query.split("&").mapNotNull { part ->
            val at = part.indexOf('=')
            if (at <= 0) null else part.substring(0, at) to URLDecoder.decode(part.substring(at + 1), "UTF-8")
        }.toMap()
        val address = params["u"] ?: return Connected.Refused(Refusal.NOT_A_CODE)
        val fingerprint = params["fp"]?.lowercase()
        if (fingerprint != null && !FINGERPRINT.matches(fingerprint)) return Connected.Refused(Refusal.NOT_A_CODE)
        return when (val typed = fromTyped(address)) {
            is Connected.To -> Connected.To(typed.target.copy(fingerprint = fingerprint))
            is Connected.Refused -> typed
        }
    }

    /** A typed address: `https` only; with no scheme, `https://` is assumed. Never `http` (APP-001.b). */
    fun fromTyped(text: String): Connected {
        val trimmed = text.trim()
        if (trimmed.isEmpty()) return Connected.Refused(Refusal.NO_HOST)
        val withScheme = if ("://" in trimmed) trimmed else "https://$trimmed"
        val uri = runCatching { URI(withScheme) }.getOrNull() ?: return Connected.Refused(Refusal.NO_HOST)
        if (!uri.scheme.equals("https", ignoreCase = true)) return Connected.Refused(Refusal.NOT_HTTPS)
        val host = uri.host?.lowercase() ?: return Connected.Refused(Refusal.NO_HOST)
        val port = if (uri.port == -1 || uri.port == 443) "" else ":${uri.port}"
        return Connected.To(Target("https://$host$port", null))
    }
}
