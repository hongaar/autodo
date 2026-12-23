package now.autodo.core

/** The one bridge between the page and the app (APP-002, APP-007, APP-008): JSON messages with the bridge's version `v`. */
object Bridge {
    const val VERSION = 1
    const val NAME = "autodoApp"

    sealed interface Message {
        /** Open the app's This phone page (APP-007). */
        data object Phone : Message

        /** The page's colours next to the phone's own bars, as `#rrggbb` (APP-008). */
        data class Colors(val top: String, val bottom: String) : Message
    }

    private val V = Regex("\"v\"\\s*:\\s*(\\d+)")
    private val TYPE = Regex("\"type\"\\s*:\\s*\"([a-z_]+)\"")
    private val COLOR = Regex("\"(top|bottom)\"\\s*:\\s*\"(#[0-9a-fA-F]{6})\"")

    /** A message the app understands, or `null`; one from a newer bridge than this app is ignored. */
    fun parse(json: String): Message? {
        val v = V.find(json)?.groupValues?.get(1)?.toIntOrNull() ?: return null
        if (v > VERSION) return null
        return when (TYPE.find(json)?.groupValues?.get(1)) {
            "phone" -> Message.Phone
            "colors" -> colors(json)
            else -> null
        }
    }

    private fun colors(json: String): Message? {
        val found = COLOR.findAll(json).associate { it.groupValues[1] to it.groupValues[2] }
        return Message.Colors(found["top"] ?: return null, found["bottom"] ?: return null)
    }

    /** Whether the phone's own icons must be dark to show on [color] (`#rrggbb`, APP-008). */
    fun isLight(color: String): Boolean {
        val (r, g, b) = listOf(1, 3, 5).map { color.substring(it, it + 2).toInt(16) }
        return (299 * r + 587 * g + 114 * b) / 1000 > 140
    }
}
