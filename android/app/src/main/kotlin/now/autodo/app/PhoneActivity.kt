package now.autodo.app

import android.Manifest
import android.content.Intent
import android.os.Bundle
import android.provider.Settings
import android.text.format.DateUtils
import android.widget.Button
import android.widget.TextView
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import java.util.concurrent.Executors
import now.autodo.core.Notices
import now.autodo.core.ThisPhone
import org.json.JSONObject

/** This phone: the address with Change, notifications, who is logged in with Log out, and both versions (APP-007). */
class PhoneActivity : AppCompatActivity() {
    private val background = Executors.newSingleThreadExecutor()

    private val askNotifications = registerForActivityResult(ActivityResultContracts.RequestPermission()) { yes ->
        if (yes) switch(on = true) else phoneSettings()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Screen(this, R.layout.activity_phone)
        findViewById<Button>(R.id.phone_change).setOnClickListener {
            startActivity(ConnectActivity.toType(this))
        }
        findViewById<Button>(R.id.phone_notices_act).setOnClickListener { notices() }
        findViewById<Button>(R.id.phone_back).setOnClickListener { finish() }
        findViewById<Button>(R.id.phone_log_out).setOnClickListener { logOut() }
        policyLink(R.id.phone_policy)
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
        val notices = Notices.of(saved.newsKey != null, Notifications.allowed(this))
        show(ThisPhone(target.origin, null, notices, appVersion(), null))
        showNotices(notices, saved.answeredAt)
        background.execute {
            val user = read(saved, "${target.origin}/api/shell")?.optString("user")?.ifEmpty { null }
            val version = read(saved, "${target.origin}/api/office/installation")
                ?.optJSONObject("version")?.optString("running")?.ifEmpty { null }
            runOnUiThread { show(ThisPhone(target.origin, user, notices, appVersion(), version)) }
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
        findViewById<TextView>(R.id.phone_versions).text =
            phone.autodoVersion?.let { getString(R.string.phone_versions, phone.appVersion, it) }
                ?: getString(R.string.phone_version, phone.appVersion)
    }

    private fun showNotices(notices: Notices, answeredAt: Long?) {
        findViewById<TextView>(R.id.phone_notices).text = when (notices) {
            Notices.OFF -> getString(R.string.notices_off)
            Notices.BLOCKED -> getString(R.string.notices_blocked)
            Notices.ON -> getString(R.string.notices_on) + " " + (
                answeredAt?.let {
                    getString(R.string.notices_answered, DateUtils.formatDateTime(this, it, DATE_AND_TIME))
                } ?: getString(R.string.notices_unanswered)
            )
        }
        findViewById<Button>(R.id.phone_notices_act).setText(
            when (notices) {
                Notices.OFF -> R.string.notices_turn_on
                Notices.BLOCKED -> R.string.notices_settings
                Notices.ON -> R.string.notices_turn_off
            },
        )
    }

    /** Turns notifications on or off, or goes to the phone's settings when those don't allow them (APP-009). */
    private fun notices() {
        val on = Phone.saved(this).newsKey != null
        when {
            on && Notifications.allowed(this) -> switch(on = false)
            on -> phoneSettings()
            Notifications.allowed(this) -> switch(on = true)
            Notifications.androidAsks -> askNotifications.launch(Manifest.permission.POST_NOTIFICATIONS)
            else -> phoneSettings()
        }
    }

    private fun phoneSettings() {
        startActivity(
            Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, packageName),
        )
    }

    private fun switch(on: Boolean) {
        val button = findViewById<Button>(R.id.phone_notices_act)
        button.isEnabled = false
        background.execute {
            val said = when {
                !on -> null.also { Notifications.turnOff(applicationContext) }
                else -> when (Notifications.turnOn(applicationContext)) {
                    Notifications.On.DONE -> null
                    Notifications.On.LOGGED_OUT -> R.string.notices_login
                    Notifications.On.FAILED -> R.string.notices_failed
                }
            }
            runOnUiThread {
                button.isEnabled = true
                if (said != null) Toast.makeText(this, said, Toast.LENGTH_LONG).show()
                if (!isFinishing) load()
            }
        }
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
                Papers.forget(this)
                startActivity(
                    Intent(this, MainActivity::class.java)
                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK),
                )
                finish()
            }
        }
    }

    private companion object {
        const val DATE_AND_TIME = DateUtils.FORMAT_SHOW_DATE or DateUtils.FORMAT_SHOW_TIME
    }
}
