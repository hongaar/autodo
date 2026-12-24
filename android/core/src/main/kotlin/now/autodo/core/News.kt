package now.autodo.core

/** What the phone's question for news decides (APP-009). autodo answers with a number and opaque marks (USR-014);
 * what to show follows from that answer and the one before it. */
object News {
    /** The shortest period Android allows for work that repeats. */
    const val EVERY_MINUTES = 15L

    sealed interface Answer {
        /** Nobody has unlocked autodo since it started. */
        data object Locked : Answer

        /** One mark for each thing that waits. */
        data class Waiting(val marks: Set<String>) : Answer

        /** This phone was removed in Your profile. */
        data object Removed : Answer

        /** Nothing autodo said: out of reach, or an answer the app doesn't know. */
        data object None : Answer
    }

    /** What the last answers said. [marks] is `null` until autodo first says what waits. */
    data class Seen(val marks: Set<String>? = null, val locked: Boolean = false)

    sealed interface Show {
        data class Things(val count: Int) : Show
        data object Locked : Show

        /** Take the notification away. */
        data object Nothing : Show

        /** Leave things as they are. */
        data object Same : Show

        /** Forget the key and stop asking. */
        data object Off : Show
    }

    data class Next(val seen: Seen, val show: Show)

    private val LOCKED = Regex("\"locked\"\\s*:\\s*(true|false)")
    private val MARKS = Regex("\"marks\"\\s*:\\s*\\[([^\\]]*)]")
    private val MARK = Regex("\"([0-9a-f]+)\"")

    /** Reads autodo's answer: its HTTP [status] and its JSON. */
    fun answer(status: Int, json: String): Answer {
        if (status == 401) return Answer.Removed
        if (status != 200) return Answer.None
        return when (LOCKED.find(json)?.groupValues?.get(1)) {
            "true" -> Answer.Locked
            "false" -> {
                val marks = MARKS.find(json)?.groupValues?.get(1) ?: return Answer.None
                Answer.Waiting(MARK.findAll(marks).map { it.groupValues[1] }.toSet())
            }
            else -> Answer.None
        }
    }

    /** What to show after [answer]. The first answer only says what waited already when notifications went on, so
     * it is no news. */
    fun next(seen: Seen, answer: Answer): Next = when (answer) {
        Answer.None -> Next(seen, Show.Same)
        Answer.Removed -> Next(Seen(), Show.Off)
        Answer.Locked -> Next(seen.copy(locked = true), if (seen.locked) Show.Same else Show.Locked)
        is Answer.Waiting -> {
            val fresh = seen.marks != null && (answer.marks - seen.marks).isNotEmpty()
            val show = when {
                fresh -> Show.Things(answer.marks.size)
                answer.marks.isEmpty() || seen.locked -> Show.Nothing
                else -> Show.Same
            }
            Next(Seen(answer.marks), show)
        }
    }

    fun address(origin: String): String = "$origin/api/phones/news"

    /** Where a phone is added, and removed with its id. */
    fun phonesAddress(origin: String): String = "$origin/api/office/profile/phones"

    /** What adding this phone sends: its name, as JSON. */
    fun newPhone(name: String): String {
        val safe = name.filter { it >= ' ' && it != '"' && it != '\\' }
        return "{\"name\":\"$safe\"}"
    }

    private val ID = Regex("\"id\"\\s*:\\s*\"([^\"]+)\"")
    private val KEY = Regex("\"key\"\\s*:\\s*\"([^\"]+)\"")

    /** The id and the key autodo gave this phone, or `null`. */
    fun added(json: String): Pair<String, String>? {
        val id = ID.find(json)?.groupValues?.get(1) ?: return null
        val key = KEY.find(json)?.groupValues?.get(1) ?: return null
        return id to key
    }

    private val BEFORE_LOGIN = listOf("/login", "/recovery", "/setup", "/tls")

    /** Whether Android's own question about notifications comes now: once, on the first page after a login, where
     * Android has that question (13 and later, APP-009.f). */
    fun asksNow(origin: String, url: String?, asked: Boolean, androidAsks: Boolean): Boolean {
        if (asked || !androidAsks || url == null || !Origins.staysInApp(origin, url)) return false
        val path = java.net.URI(url).path.orEmpty()
        return BEFORE_LOGIN.none { path == it || path.startsWith("$it/") }
    }
}
