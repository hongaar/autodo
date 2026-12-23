package now.autodo.app

import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.OpenableColumns
import android.text.format.Formatter
import android.view.View
import android.widget.Button
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.IntentCompat
import java.io.File
import java.util.concurrent.Executors
import now.autodo.core.Origins
import now.autodo.core.Pages
import now.autodo.core.Share

/** Share to autodo: a PDF or a picture goes to the Papers Inbox, text opens Find or ask (APP-006). */
class ShareActivity : AppCompatActivity() {
    private val background = Executors.newSingleThreadExecutor()
    private var file: File? = null
    private var mime: String = "application/octet-stream"

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val target = Phone.target(this)
        if (target == null) {
            Toast.makeText(this, R.string.share_not_connected, Toast.LENGTH_LONG).show()
            startActivity(Intent(this, ConnectActivity::class.java))
            finish()
            return
        }
        val pendingPath = intent.getStringExtra(EXTRA_FILE)?.takeIf { ownCopy(it) }
        val type = intent.getStringExtra(EXTRA_MIME) ?: intent.type
        when (Share.kind(type)) {
            Share.Kind.TEXT -> {
                val text = intent.getStringExtra(Intent.EXTRA_TEXT).orEmpty()
                open(Share.findAddress(target.origin, text))
                finish()
            }
            Share.Kind.PAPER -> {
                Screen(this, R.layout.activity_share)
                mime = type ?: mime
                findViewById<Button>(R.id.share_cancel).setOnClickListener { finish() }
                findViewById<Button>(R.id.share_put).setOnClickListener { put() }
                findViewById<Button>(R.id.share_open).setOnClickListener {
                    open("${target.origin}/papers")
                    finish()
                }
                if (pendingPath != null) {
                    ready(File(pendingPath))
                } else {
                    val uri = IntentCompat.getParcelableExtra(intent, Intent.EXTRA_STREAM, Uri::class.java)
                    if (uri == null) nothing() else copy(uri)
                }
            }
            Share.Kind.NONE -> nothing()
        }
    }

    override fun onDestroy() {
        background.shutdown()
        super.onDestroy()
    }

    /** Only the app's own copy of a shared file comes back after a login, never a path another app names. */
    private fun ownCopy(path: String): Boolean {
        if (intent.action != null) return false
        val folder = File(cacheDir, "shared").canonicalPath + File.separator
        return File(path).canonicalPath.startsWith(folder)
    }

    private fun nothing() {
        Toast.makeText(this, R.string.share_nothing, Toast.LENGTH_LONG).show()
        finish()
    }

    private fun open(url: String) {
        startActivity(
            Intent(this, MainActivity::class.java)
                .putExtra(MainActivity.EXTRA_LOAD, url)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP),
        )
    }

    /** Copies the shared file into the app's cache, so it is still there after a login (APP-006.b). */
    private fun copy(uri: Uri) {
        enable(false)
        background.execute {
            val name = Pages.downloadName(displayName(uri), uri.lastPathSegment ?: "shared")
            val copied = runCatching {
                val folder = File(cacheDir, "shared").apply { mkdirs() }
                folder.listFiles()?.forEach { it.delete() }
                val into = File(folder, name)
                requireNotNull(contentResolver.openInputStream(uri)).use { input ->
                    into.outputStream().use { input.copyTo(it) }
                }
                into
            }.getOrNull()
            runOnUiThread { if (copied == null) nothing() else ready(copied) }
        }
    }

    private fun displayName(uri: Uri): String? = runCatching {
        contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { cursor ->
            if (cursor.moveToFirst()) "filename=\"${cursor.getString(0)}\"" else null
        }
    }.getOrNull()

    private fun ready(shared: File) {
        file = shared
        findViewById<TextView>(R.id.share_name).text = shared.name
        findViewById<TextView>(R.id.share_size).text = Formatter.formatShortFileSize(this, shared.length())
        enable(true)
    }

    private fun enable(on: Boolean) {
        findViewById<Button>(R.id.share_put).isEnabled = on
    }

    private fun say(text: String) {
        findViewById<TextView>(R.id.share_status).apply {
            this.text = text
            visibility = View.VISIBLE
        }
    }

    private fun put() {
        val shared = file ?: return
        val saved = Phone.saved(this)
        val target = saved.target ?: return
        enable(false)
        say(getString(R.string.share_busy))
        background.execute {
            val code = runCatching {
                val connection = Net.open(saved, Share.uploadAddress(target.origin, shared.name))
                connection.requestMethod = "POST"
                connection.doOutput = true
                connection.setRequestProperty("Content-Type", mime)
                connection.setFixedLengthStreamingMode(shared.length())
                connection.outputStream.use { out -> shared.inputStream().use { it.copyTo(out) } }
                connection.responseCode
            }.getOrDefault(-1)
            runOnUiThread {
                when (code) {
                    200 -> {
                        shared.delete()
                        findViewById<View>(R.id.share_ask).visibility = View.GONE
                        findViewById<View>(R.id.share_status).visibility = View.GONE
                        findViewById<View>(R.id.share_done).visibility = View.VISIBLE
                    }
                    401 -> {
                        // Log in first, then come back to the same file (APP-006.b).
                        pending = Pending(shared.path, mime)
                        Toast.makeText(this, R.string.share_login, Toast.LENGTH_LONG).show()
                        open(Share.loginAddress(target.origin))
                        finish()
                    }
                    else -> {
                        say(getString(R.string.share_failed, if (code < 0) shared.name else "HTTP $code"))
                        enable(true)
                    }
                }
            }
        }
    }

    private data class Pending(val path: String, val mime: String)

    companion object {
        private const val EXTRA_FILE = "now.autodo.app.FILE"
        private const val EXTRA_MIME = "now.autodo.app.MIME"

        /** A shared file waiting for a login; only in memory, gone with the app. */
        private var pending: Pending? = null

        /** Once the page is past the login, ask "Put this in Papers?" again for the waiting file (APP-006.b). */
        fun resumeAfterLogin(activity: Activity, url: String, origin: String) {
            val waiting = pending ?: return
            if (!Origins.staysInApp(origin, url) || Uri.parse(url).path.orEmpty().startsWith("/login")) return
            pending = null
            activity.startActivity(
                Intent(activity, ShareActivity::class.java)
                    .putExtra(EXTRA_FILE, waiting.path)
                    .putExtra(EXTRA_MIME, waiting.mime),
            )
        }
    }
}
