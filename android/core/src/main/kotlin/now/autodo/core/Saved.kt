package now.autodo.core

/** Key-value storage: the app's private SharedPreferences on a phone, a map in tests. */
interface Store {
    fun get(key: String): String?
    fun put(values: Map<String, String?>)
}

/** What the app keeps: the address, the pinned fingerprint and the pinned CA certificate, nothing else (P1). */
class Saved(private val store: Store) {
    val target: Target?
        get() = store.get(ORIGIN)?.let { Target(it, store.get(FINGERPRINT)) }

    /** The pinned CA certificate (DER, Base64), when the code named a fingerprint. */
    val ca: String? get() = store.get(CA)

    /** Keep [target] and its CA certificate, forgetting the address before it and all that came with it (APP-001.e). */
    fun connect(target: Target, caBase64: String?) {
        store.put(mapOf(ORIGIN to target.origin, FINGERPRINT to target.fingerprint, CA to caBase64))
    }

    private companion object {
        const val ORIGIN = "origin"
        const val FINGERPRINT = "fingerprint"
        const val CA = "ca"
    }
}
