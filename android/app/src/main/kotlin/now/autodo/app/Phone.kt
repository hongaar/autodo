package now.autodo.app

import android.content.Context
import android.webkit.CookieManager
import now.autodo.core.Saved
import now.autodo.core.Store
import now.autodo.core.Target

/** The app's private preferences as the core's [Store]: nothing else is kept on the phone (P1). */
private class PreferenceStore(context: Context) : Store {
    private val prefs = context.getSharedPreferences("autodo", Context.MODE_PRIVATE)

    override fun get(key: String): String? = prefs.getString(key, null)

    override fun put(values: Map<String, String?>) {
        prefs.edit().apply {
            clear()
            values.forEach { (key, value) -> if (value != null) putString(key, value) }
        }.apply()
    }
}

/** What this phone keeps about the household's autodo. */
object Phone {
    fun saved(context: Context): Saved = Saved(PreferenceStore(context.applicationContext))

    fun target(context: Context): Target? = saved(context).target

    /** The session's cookies for [origin], as the WebView holds them. */
    fun cookies(origin: String): String? = CookieManager.getInstance().getCookie(origin)

    /** Forget the session, for Log out and for a new address (APP-001.e, APP-007). */
    fun forgetSession() {
        CookieManager.getInstance().apply {
            removeAllCookies(null)
            flush()
        }
    }
}
