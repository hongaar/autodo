package now.autodo.core

import java.net.URI

/** Only the connected autodo in the app (APP-002). */
object Origins {
    /** `https://host[:port]` of [url], or `null`. */
    fun of(url: String): String? {
        val uri = runCatching { URI(url) }.getOrNull() ?: return null
        val scheme = uri.scheme?.lowercase() ?: return null
        val host = uri.host?.lowercase() ?: return null
        val port = when {
            uri.port == -1 -> ""
            scheme == "https" && uri.port == 443 -> ""
            scheme == "http" && uri.port == 80 -> ""
            else -> ":${uri.port}"
        }
        return "$scheme://$host$port"
    }

    /** Whether [url] opens inside the app; any other origin opens in the phone's browser (APP-002.a). */
    fun staysInApp(connected: String, url: String): Boolean = of(url) == connected

    /** The origins that get the app's bridge: the connected one, nothing else (APP-002.b). */
    fun bridgeRules(connected: String): Set<String> = setOf(connected)
}
