package now.autodo.app

import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.view.View
import android.view.inputmethod.EditorInfo
import android.widget.Button
import android.widget.EditText
import android.widget.TextView
import androidx.activity.OnBackPressedCallback
import androidx.appcompat.app.AppCompatActivity
import com.journeyapps.barcodescanner.ScanContract
import com.journeyapps.barcodescanner.ScanOptions
import java.util.concurrent.Executors
import now.autodo.core.Connect
import now.autodo.core.Connected
import now.autodo.core.Refusal
import now.autodo.core.Target

/** Connect to your autodo: scan the Add a phone code, or type the address (APP-001). */
class ConnectActivity : AppCompatActivity() {
    private lateinit var buttons: List<View>
    private val background = Executors.newSingleThreadExecutor()

    // ZXing scans on the phone itself: nothing goes to Google or anyone else (P1).
    private val scanner = registerForActivityResult(ScanContract()) { result ->
        result.contents?.let { use(Connect.fromCode(it)) }
    }

    /** From Type the address, Back goes to the code first, unless the page was opened to change the address. */
    private val backToCode = object : OnBackPressedCallback(false) {
        override fun handleOnBackPressed() = show(typing = false)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Screen(this, R.layout.activity_connect)
        val address = findViewById<EditText>(R.id.type_address)
        val scan = findViewById<Button>(R.id.connect_scan)
        val type = findViewById<Button>(R.id.connect_type)
        val go = findViewById<Button>(R.id.type_go)
        buttons = listOf(scan, type, go, address)
        if (savedInstanceState == null) Phone.target(this)?.let { address.setText(it.origin) }
        scan.setOnClickListener { scan() }
        type.setOnClickListener { show(typing = true) }
        go.setOnClickListener { use(Connect.fromTyped(address.text.toString())) }
        address.setOnEditorActionListener { _, action, _ ->
            (action == EditorInfo.IME_ACTION_GO).also { if (it) go.performClick() }
        }
        findViewById<Button>(R.id.type_back).setOnClickListener { onBackPressedDispatcher.onBackPressed() }
        policyLink(R.id.connect_policy)
        onBackPressedDispatcher.addCallback(this, backToCode)
        show(typing = savedInstanceState?.getBoolean(EXTRA_TYPE) ?: intent.getBooleanExtra(EXTRA_TYPE, false))
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        outState.putBoolean(EXTRA_TYPE, typing())
    }

    private fun typing() = findViewById<View>(R.id.type_page).visibility == View.VISIBLE

    private fun show(typing: Boolean) {
        findViewById<View>(R.id.type_page).visibility = if (typing) View.VISIBLE else View.GONE
        findViewById<View>(R.id.connect_page).visibility = if (typing) View.GONE else View.VISIBLE
        backToCode.isEnabled = typing && !intent.getBooleanExtra(EXTRA_TYPE, false)
    }

    override fun onDestroy() {
        background.shutdown()
        super.onDestroy()
    }

    private fun scan() {
        scanner.launch(
            ScanOptions()
                .setDesiredBarcodeFormats(ScanOptions.QR_CODE)
                .setPrompt(getString(R.string.connect_scanning))
                .setBeepEnabled(false)
                .setOrientationLocked(false),
        )
    }

    private fun use(connected: Connected) {
        when (connected) {
            is Connected.Refused -> say(
                when (connected.why) {
                    Refusal.NOT_A_CODE -> getString(R.string.refused_not_a_code)
                    Refusal.NOT_HTTPS -> getString(R.string.refused_not_https)
                    Refusal.NO_HOST -> getString(R.string.refused_no_host)
                },
            )
            is Connected.To -> check(connected.target)
        }
    }

    private fun check(target: Target) {
        busy(true)
        say(getString(R.string.connect_busy), refused = false)
        background.execute {
            val checked = Net.check(target)
            runOnUiThread {
                busy(false)
                when (checked) {
                    is Net.Checked.Fine -> keep(target, checked.caBase64)
                    Net.Checked.Untrusted -> say(getString(R.string.refused_untrusted))
                    Net.Checked.WrongCertificate -> say(getString(R.string.refused_wrong_certificate))
                    Net.Checked.Unreachable -> say(getString(R.string.refused_unreachable, target.origin))
                }
            }
        }
    }

    /** Keep the new address and forget the old one with its session (APP-001.e). */
    private fun keep(target: Target, caBase64: String?) {
        val saved = Phone.saved(this)
        if (saved.target?.origin != target.origin) {
            Phone.forgetSession()
            Papers.forget(this)
            Notifications.stop(this)
        }
        saved.connect(target, caBase64)
        startActivity(
            Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK),
        )
        finish()
    }

    private fun busy(on: Boolean) = buttons.forEach { it.isEnabled = !on }

    /** Says [text] on the page in view: what went wrong in red, what is going on in ink. */
    private fun say(text: String, refused: Boolean = true) {
        findViewById<TextView>(if (typing()) R.id.type_status else R.id.connect_status).apply {
            this.text = text
            setTextColor(getColor(if (refused) R.color.stamp else R.color.ink))
            visibility = View.VISIBLE
        }
    }

    companion object {
        private const val EXTRA_TYPE = "now.autodo.app.TYPE"

        /** Connect, opened at Type the address with the address it has now. */
        fun toType(context: Context): Intent =
            Intent(context, ConnectActivity::class.java).putExtra(EXTRA_TYPE, true)
    }
}
