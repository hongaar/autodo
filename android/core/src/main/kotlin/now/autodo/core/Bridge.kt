package now.autodo.core

/** The one bridge between the page and the app (APP-002, APP-007): JSON messages with the bridge's version `v`. */
object Bridge {
    const val VERSION = 1
    const val NAME = "autodoApp"

    sealed interface Message {
        /** Open the app's This phone page (APP-007). */
        data object Phone : Message
    }

    private val V = Regex("\"v\"\\s*:\\s*(\\d+)")
    private val TYPE = Regex("\"type\"\\s*:\\s*\"([a-z_]+)\"")

    /** A message the app understands, or `null`; one from a newer bridge than this app is ignored. */
    fun parse(json: String): Message? {
        val v = V.find(json)?.groupValues?.get(1)?.toIntOrNull() ?: return null
        if (v > VERSION) return null
        return when (TYPE.find(json)?.groupValues?.get(1)) {
            "phone" -> Message.Phone
            else -> null
        }
    }
}
