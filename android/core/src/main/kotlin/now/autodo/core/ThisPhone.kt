package now.autodo.core

/** Notifications on the This phone page (APP-007, APP-009). */
enum class Notices {
    ON,
    OFF,

    /** On in the app, but the phone's own settings don't let it show any. */
    BLOCKED;

    companion object {
        fun of(hasKey: Boolean, allowed: Boolean): Notices = when {
            !hasKey -> OFF
            allowed -> ON
            else -> BLOCKED
        }
    }
}

/** The lines of the This phone page (APP-007). */
data class ThisPhone(
    val address: String,
    val user: String?,
    val notices: Notices,
    val appVersion: String,
    val autodoVersion: String?,
) {
    val loggedIn: Boolean get() = user != null
}
