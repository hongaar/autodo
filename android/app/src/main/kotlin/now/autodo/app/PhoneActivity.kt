package now.autodo.app

import android.content.Intent
import android.os.Bundle
import android.widget.Button
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import java.util.concurrent.Executors
import now.autodo.core.ThisPhone
import org.json.JSONObject

/** This phone: the address with Change, who is logged in with Log out, and both versions (APP-007). */
class PhoneActivity : AppCompatActivity() {
    private val background = Executors.newSingleThreadExecutor()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_phone)
        findViewById<Button>(R.id.phone_change).setOnClickListener {
            startActivity(Intent(this, ConnectActivity::class.java))
        }
        findViewById<Button>(R.id.phone_back).setOnClickListener { finish() }
        findViewById<Button>(R.id.phone_log_out).setOnClickListener { logOut() }
    }

    override fun onResume() {
        super.onResume()
        load()
    }

    override fun onDestroy() {
        background.shutdown()
        super.onDestroy()
    }

    private fun appVersion(): String = packageManager.getPackageInfo(packageName, 0).versionName ?: "?"

    private fun load() {
        val saved = Phone.saved(this)
        val target = saved.target ?: return finish()
        show(ThisPhone(target.origin, null, appVersion(), null))
        background.execute {
            val user = read(saved, "${target.origin}/api/shell")?.optString("user")?.ifEmpty { null }
            val version = read(saved, "${target.origin}/api/office/installation")
                ?.optJSONObject("version")?.optString("running")?.ifEmpty { null }
            runOnUiThread { show(ThisPhone(target.origin, user, appVersion(), version)) }
        }
    }

    private fun read(saved: now.autodo.core.Saved, url: String): JSONObject? = runCatching {
        val connection = Net.open(saved, url)
        if (connection.responseCode != 200) return null
        JSONObject(connection.inputStream.bufferedReader().use { it.readText() })
    }.getOrNull()

    private fun show(phone: ThisPhone) {
        findViewById<TextView>(R.id.phone_address).text = phone.address
        findViewById<TextView>(R.id.phone_user).text =
            phone.user?.let { getString(R.string.phone_logged_in, it) } ?: getString(R.string.phone_logged_out)
        findViewById<Button>(R.id.phone_log_out).isEnabled = phone.loggedIn
        findViewById<TextView>(R.id.phone_app_version).text = getString(R.string.phone_app_version, phone.appVersion)
        findViewById<TextView>(R.id.phone_autodo_version).text =
            phone.autodoVersion?.let { getString(R.string.phone_autodo_version, it) }
                ?: getString(R.string.phone_autodo_unknown)
    }

    private fun logOut() {
        val saved = Phone.saved(this)
        val target = saved.target ?: return
        background.execute {
            runCatching {
                val connection = Net.open(saved, "${target.origin}/api/shell/logout")
                connection.requestMethod = "POST"
                connection.responseCode
            }
            runOnUiThread {
                Phone.forgetSession()
                startActivity(
                    Intent(this, MainActivity::class.java)
                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK),
                )
                finish()
            }
        }
    }
}
