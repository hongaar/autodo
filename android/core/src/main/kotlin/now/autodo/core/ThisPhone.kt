package now.autodo.core

/** The lines of the This phone page (APP-007). */
data class ThisPhone(val address: String, val user: String?, val appVersion: String, val autodoVersion: String?) {
    val loggedIn: Boolean get() = user != null
}
