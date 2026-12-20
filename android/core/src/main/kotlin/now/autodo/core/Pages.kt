package now.autodo.core

import java.net.URLDecoder

/** What the app shows around the page: out of reach (APP-003), files and downloads (APP-005), the WebView's
 * settings (APP-004). */
object Pages {
    /** WebView error codes (android.webkit.WebViewClient) that mean the instance doesn't answer. */
    private val UNREACHABLE = setOf(-1, -2, -6, -7, -8, -15)

    /** Whether a failed main-page load shows "I can't reach autodo" (APP-003.a). */
    fun outOfReach(errorCode: Int): Boolean = errorCode in UNREACHABLE

    /** Whether a file field may be filled with a new photo: it takes images, PDFs or anything (APP-005.a). */
    fun offersCamera(acceptTypes: List<String>): Boolean {
        val types = acceptTypes.flatMap { it.split(',') }.map { it.trim().lowercase() }.filter { it.isNotEmpty() }
        return types.isEmpty() || types.any { it == "*/*" || it.startsWith("image/") || it == "application/pdf" || it == ".pdf" }
    }

    /** The name a download is saved under: the one the instance gives, else the address's last part (APP-005.b). */
    fun downloadName(contentDisposition: String?, url: String): String {
        val header = contentDisposition.orEmpty()
        val star = Regex("filename\\*\\s*=\\s*UTF-8''([^;]+)", RegexOption.IGNORE_CASE).find(header)
        val plain = Regex("filename\\s*=\\s*\"([^\"]+)\"", RegexOption.IGNORE_CASE).find(header)
            ?: Regex("filename\\s*=\\s*([^;]+)", RegexOption.IGNORE_CASE).find(header)
        val raw = star?.groupValues?.get(1)?.let { URLDecoder.decode(it, "UTF-8") }
            ?: plain?.groupValues?.get(1)?.trim()
            ?: url.substringBefore('?').substringAfterLast('/').let { URLDecoder.decode(it, "UTF-8") }
        val safe = raw.replace(Regex("[/\\\\:*?\"<>|\\u0000-\\u001f]"), "_").trim().trimStart('.')
        return safe.ifEmpty { "download" }
    }

    /** The WebView's settings: scripts for the frontend, passkeys for the app (APP-004), nothing from files. */
    data class WebSettings(
        val javaScript: Boolean = true,
        val domStorage: Boolean = true,
        val passkeysForApp: Boolean = true,
        val fileAccess: Boolean = false,
        val contentAccess: Boolean = false,
        val mixedContent: Boolean = false,
    )

    val WEB = WebSettings()
}
