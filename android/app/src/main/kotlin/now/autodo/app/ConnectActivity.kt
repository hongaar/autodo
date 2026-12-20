package now.autodo.app

import android.content.Intent
import android.os.Bundle
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.TextView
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
    private lateinit var status: TextView
    private lateinit var buttons: List<View>
    private val background = Executors.newSingleThreadExecutor()

    // ZXing scans on the phone itself: nothing goes to Google or anyone else (P1).
    private val scanner = registerForActivityResult(ScanContract()) { result ->
        result.contents?.let { use(Connect.fromCode(it)) }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_connect)
        status = findViewById(R.id.connect_status)
        val address = findViewById<EditText>(R.id.connect_address)
        val scan = findViewById<Button>(R.id.connect_scan)
        val go = findViewById<Button>(R.id.connect_go)
        buttons = listOf(scan, go, address)
        Phone.target(this)?.let { address.setText(it.origin) }
        scan.setOnClickListener { scan() }
        go.setOnClickListener { use(Connect.fromTyped(address.text.toString())) }
    }

    override fun onDestroy() {
        background.shutdown()
        super.onDestroy()
    }

    private fun scan() {
        scanner.launch(
            ScanOptions()
                .setDesiredBarcodeFormats(ScanOptions.QR_CODE)
                .setPrompt(getString(R.string.connect_scan))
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
        say(getString(R.string.connect_busy))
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
        if (saved.target?.origin != target.origin) Phone.forgetSession()
        saved.connect(target, caBase64)
        startActivity(
            Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK),
        )
        finish()
    }

    private fun busy(on: Boolean) = buttons.forEach { it.isEnabled = !on }

    private fun say(text: String) {
        status.text = text
        status.visibility = View.VISIBLE
    }
}
