package now.autodo.core

import java.net.URLEncoder

/** Share to autodo (APP-006). */
object Share {
    enum class Kind { PAPER, TEXT, NONE }

    /** A PDF or an image becomes a paper; text opens Find or ask. */
    fun kind(mime: String?): Kind = when {
        mime == null -> Kind.NONE
        mime == "application/pdf" || mime.startsWith("image/") -> Kind.PAPER
        mime.startsWith("text/") -> Kind.TEXT
        else -> Kind.NONE
    }

    /** Where a shared file goes: the Papers Inbox, through the instance's own API (ARC-020). */
    fun uploadAddress(origin: String, name: String): String = "$origin/api/papers?name=${encode(name)}"

    /** Find or ask with the shared text in its field (APP-006.c). */
    fun findAddress(origin: String, text: String): String = "$origin/find?q=${encode(text.trim())}"

    /** The login, coming back to the app's own start afterwards (APP-006.b). */
    fun loginAddress(origin: String): String = "$origin/login"

    private fun encode(value: String): String = URLEncoder.encode(value, "UTF-8").replace("+", "%20")
}
