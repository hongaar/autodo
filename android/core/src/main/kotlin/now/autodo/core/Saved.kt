package now.autodo.core

/** Key-value storage: the app's private SharedPreferences on a phone, a map in tests. */
interface Store {
    fun get(key: String): String?

    /** Replaces everything that was kept with [values]. */
    fun put(values: Map<String, String?>)
}

/** What the app keeps (P1): the address, the pinned fingerprint and CA certificate, and what its notifications need,
 * which is a key that can only ask for news and the marks of the last answer (APP-009). */
class Saved(private val store: Store) {
    val target: Target?
        get() = store.get(ORIGIN)?.let { Target(it, store.get(FINGERPRINT)) }

    /** The pinned CA certificate (DER, Base64), when the code named a fingerprint. */
    val ca: String? get() = store.get(CA)

    /** The key this phone asks for news with; `null` while notifications are off. */
    val newsKey: String? get() = store.get(NEWS_KEY)

    /** This phone's id in Your profile. */
    val phoneId: String? get() = store.get(PHONE_ID)

    /** Whether Android's own question about notifications has been asked (APP-009.f). */
    val asked: Boolean get() = store.get(ASKED) != null

    /** When autodo last answered the question for news, in milliseconds. */
    val answeredAt: Long? get() = store.get(ANSWERED)?.toLongOrNull()

    val seen: News.Seen
        get() = News.Seen(
            store.get(MARKS)?.let { kept -> kept.split(',').filter { it.isNotEmpty() }.toSet() },
            store.get(LOCKED) != null,
        )

    /** Keep [target] and its CA certificate. Another address forgets the one before it and all that came with it
     * (APP-001.e, APP-009.g); the same one keeps its notifications. */
    fun connect(target: Target, caBase64: String?) = synchronized(LOCK) {
        val new = mapOf(ORIGIN to target.origin, FINGERPRINT to target.fingerprint, CA to caBase64)
        store.put(if (store.get(ORIGIN) == target.origin) all() + new else new)
    }

    fun rememberAsked() = change(mapOf(ASKED to "1"))

    /** Notifications are on for [origin]: autodo gave this phone [id] and [key]. `false` when the address has
     * changed since. */
    fun newsOn(origin: String, id: String, key: String): Boolean = synchronized(LOCK) {
        if (store.get(ORIGIN) != origin) return false
        store.put(all() + NO_NEWS + mapOf(PHONE_ID to id, NEWS_KEY to key))
        true
    }

    fun newsOff() = change(NO_NEWS)

    /** Keep what the answer to [key] said, unless notifications went off or to another address meanwhile. */
    fun remember(key: String, seen: News.Seen, at: Long): Boolean = synchronized(LOCK) {
        if (store.get(NEWS_KEY) != key) return false
        val marks = seen.marks?.joinToString(",")
        store.put(all() + mapOf(MARKS to marks, LOCKED to if (seen.locked) "1" else null, ANSWERED to "$at"))
        true
    }

    private fun change(values: Map<String, String?>) = synchronized(LOCK) { store.put(all() + values) }

    private fun all(): Map<String, String?> = KEYS.associateWith { store.get(it) }

    private companion object {
        /** The page and the check in the background both write. */
        val LOCK = Any()
        const val ORIGIN = "origin"
        const val FINGERPRINT = "fingerprint"
        const val CA = "ca"
        const val ASKED = "asked"
        const val PHONE_ID = "phone"
        const val NEWS_KEY = "news-key"
        const val MARKS = "marks"
        const val LOCKED = "locked"
        const val ANSWERED = "answered"
        val NO_NEWS: Map<String, String?> =
            listOf(PHONE_ID, NEWS_KEY, MARKS, LOCKED, ANSWERED).associateWith { null }
        val KEYS = listOf(ORIGIN, FINGERPRINT, CA, ASKED) + NO_NEWS.keys
    }
}
