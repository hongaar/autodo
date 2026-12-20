package now.autodo.app

import android.annotation.SuppressLint
import android.content.ContentValues
import android.content.Intent
import android.graphics.Bitmap
import android.net.Uri
import android.net.http.SslError
import android.os.Bundle
import android.provider.MediaStore
import android.view.View
import android.webkit.SslErrorHandler
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.TextView
import android.widget.Toast
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.FileProvider
import androidx.webkit.WebSettingsCompat
import androidx.webkit.WebViewCompat
import androidx.webkit.WebViewFeature
import java.io.File
import java.net.URL
import java.util.concurrent.Executors
import now.autodo.core.Bridge
import now.autodo.core.Origins
import now.autodo.core.Pages
import now.autodo.core.Target
import now.autodo.core.Trust

/** The household's own autodo in a WebView, and nothing else (APP-002 to APP-005). */
class MainActivity : AppCompatActivity() {
    private lateinit var web: WebView
    private lateinit var reach: View
    private lateinit var target: Target
    private var mainFailed = false
    private var choosing: ValueCallback<Array<Uri>>? = null
    private var photo: Uri? = null
    private val background = Executors.newSingleThreadExecutor()

    private val pickFile = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        choosing?.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(result.resultCode, result.data))
        choosing = null
    }

    private val takePhoto = registerForActivityResult(ActivityResultContracts.TakePicture()) { taken ->
        val uri = photo
        choosing?.onReceiveValue(if (taken && uri != null) arrayOf(uri) else null)
        choosing = null
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val connected = Phone.target(this)
        if (connected == null) {
            startActivity(Intent(this, ConnectActivity::class.java))
            finish()
            return
        }
        target = connected
        setContentView(R.layout.activity_main)
        web = findViewById(R.id.web)
        reach = findViewById(R.id.reach)
        findViewById<Button>(R.id.reach_again).setOnClickListener { web.reload() }
        findViewById<Button>(R.id.reach_change).setOnClickListener {
            startActivity(Intent(this, ConnectActivity::class.java))
        }
        setUp()
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (web.canGoBack()) web.goBack() else finish()
            }
        })
        if (savedInstanceState == null || web.restoreState(savedInstanceState) == null) {
            web.loadUrl(startAddress(intent))
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        val connected = Phone.target(this) ?: return
        if (connected != target) {
            // A new address (APP-001.e): start afresh on it.
            recreate()
            return
        }
        intent.getStringExtra(EXTRA_LOAD)?.let { web.loadUrl(startAddress(intent)) }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        if (::web.isInitialized) web.saveState(outState)
    }

    override fun onDestroy() {
        background.shutdown()
        super.onDestroy()
    }

    /** The connected address, or a page of it the share sheet asked for. */
    private fun startAddress(intent: Intent?): String {
        val asked = intent?.getStringExtra(EXTRA_LOAD)
        return if (asked != null && Origins.staysInApp(target.origin, asked)) asked else target.origin
    }

    @SuppressLint("SetJavaScriptEnabled")
    private fun setUp() {
        val settings = this.web.settings
        val wanted = Pages.WEB
        settings.javaScriptEnabled = wanted.javaScript
        settings.domStorageEnabled = wanted.domStorage
        settings.allowFileAccess = wanted.fileAccess
        settings.allowContentAccess = wanted.contentAccess
        settings.mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
        settings.cacheMode = WebSettings.LOAD_DEFAULT
        settings.setSupportMultipleWindows(false)
        if (wanted.passkeysForApp && WebViewFeature.isFeatureSupported(WebViewFeature.WEB_AUTHENTICATION)) {
            // Passkeys for this app on the connected page; the instance names the app in assetlinks.json (APP-004).
            WebSettingsCompat.setWebAuthenticationSupport(settings, WebSettingsCompat.WEB_AUTHENTICATION_SUPPORT_FOR_APP)
        }
        if (WebViewFeature.isFeatureSupported(WebViewFeature.WEB_MESSAGE_LISTENER)) {
            // The one bridge, for the connected origin only (APP-002.b).
            WebViewCompat.addWebMessageListener(
                this.web, Bridge.NAME, Origins.bridgeRules(target.origin),
            ) { _, message, origin, isMainFrame, _ ->
                if (isMainFrame && Origins.of(origin.toString()) == target.origin) {
                    when (Bridge.parse(message.data.orEmpty())) {
                        Bridge.Message.Phone -> startActivity(Intent(this, PhoneActivity::class.java))
                        null -> Unit
                    }
                }
            }
        }
        this.web.webViewClient = Client()
        this.web.webChromeClient = Chrome()
        this.web.setDownloadListener { url, _, disposition, mime, _ -> download(url, disposition, mime) }
    }

    private inner class Client : WebViewClient() {
        override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
            val url = request.url.toString()
            if (Origins.staysInApp(target.origin, url)) return false
            // Any other site opens in the phone's browser (APP-002.a).
            runCatching { startActivity(Intent(Intent.ACTION_VIEW, request.url)) }
            return true
        }

        override fun onPageStarted(view: WebView, url: String, favicon: Bitmap?) {
            mainFailed = false
        }

        override fun onPageFinished(view: WebView, url: String) {
            if (!mainFailed) reach.visibility = View.GONE
            ShareActivity.resumeAfterLogin(this@MainActivity, url, target.origin)
        }

        override fun doUpdateVisitedHistory(view: WebView, url: String, isReload: Boolean) {
            ShareActivity.resumeAfterLogin(this@MainActivity, url, target.origin)
        }

        override fun onReceivedError(view: WebView, request: WebResourceRequest, error: WebResourceError) {
            if (request.isForMainFrame && Pages.outOfReach(error.errorCode)) showOutOfReach()
        }

        override fun onReceivedSslError(view: WebView, handler: SslErrorHandler, error: SslError) {
            // Never ignore a certificate error: go on only with the instance CA the code pinned (APP-001.c, d).
            val leaf = error.certificate.x509Certificate
            val host = runCatching { URL(error.url).host }.getOrNull()
            val saved = Phone.saved(this@MainActivity)
            val ok = leaf != null && host != null && Origins.staysInApp(target.origin, error.url) &&
                Trust.accepts(host, leaf, Net.pinnedCa(saved), target.fingerprint)
            if (ok) {
                handler.proceed()
            } else {
                handler.cancel()
                Toast.makeText(this@MainActivity, R.string.refused_untrusted, Toast.LENGTH_LONG).show()
                startActivity(Intent(this@MainActivity, ConnectActivity::class.java))
            }
        }
    }

    private fun showOutOfReach() {
        mainFailed = true
        findViewById<TextView>(R.id.reach_body).text =
            getString(R.string.reach_body, Uri.parse(target.origin).host ?: target.origin)
        reach.visibility = View.VISIBLE
    }

    private inner class Chrome : WebChromeClient() {
        override fun onShowFileChooser(
            view: WebView,
            callback: ValueCallback<Array<Uri>>,
            params: FileChooserParams,
        ): Boolean {
            choosing?.onReceiveValue(null)
            choosing = callback
            val files = { runCatching { pickFile.launch(params.createIntent()) }.onFailure { cancelChoosing() } }
            if (!Pages.offersCamera(params.acceptTypes.toList())) {
                files()
                return true
            }
            // Take a photo next to the phone's files (APP-005.a).
            AlertDialog.Builder(this@MainActivity)
                .setTitle(R.string.file_pick)
                .setItems(arrayOf(getString(R.string.file_photo), getString(R.string.file_files))) { _, which ->
                    if (which == 0) photograph() else files()
                }
                .setOnCancelListener { cancelChoosing() }
                .show()
            return true
        }
    }

    private fun cancelChoosing() {
        choosing?.onReceiveValue(null)
        choosing = null
    }

    private fun photograph() {
        val folder = File(cacheDir, "photos").apply { mkdirs() }
        folder.listFiles()?.forEach { it.delete() }
        val file = File(folder, "photo-${System.currentTimeMillis()}.jpg")
        val uri = FileProvider.getUriForFile(this, "$packageName.files", file)
        photo = uri
        runCatching { takePhoto.launch(uri) }.onFailure { cancelChoosing() }
    }

    /** Saves a download of the connected autodo in Downloads, with the page's session (APP-005.b). */
    private fun download(url: String, disposition: String?, mime: String?) {
        if (!Origins.staysInApp(target.origin, url)) {
            runCatching { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url))) }
            return
        }
        val name = Pages.downloadName(disposition, url)
        val saved = Phone.saved(this)
        background.execute {
            val done = runCatching {
                val connection = Net.open(saved, url)
                if (connection.responseCode != 200) error("HTTP ${connection.responseCode}")
                val values = ContentValues().apply {
                    put(MediaStore.Downloads.DISPLAY_NAME, name)
                    put(MediaStore.Downloads.MIME_TYPE, mime ?: connection.contentType ?: "application/octet-stream")
                    put(MediaStore.Downloads.IS_PENDING, 1)
                }
                val item = contentResolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values)
                    ?: error("no Downloads")
                contentResolver.openOutputStream(item).use { out ->
                    connection.inputStream.use { it.copyTo(requireNotNull(out)) }
                }
                values.clear()
                values.put(MediaStore.Downloads.IS_PENDING, 0)
                contentResolver.update(item, values, null, null)
            }.isSuccess
            runOnUiThread {
                val text = if (done) getString(R.string.downloaded, name) else getString(R.string.share_failed, name)
                Toast.makeText(this, text, Toast.LENGTH_LONG).show()
            }
        }
    }

    companion object {
        /** A page of the connected autodo to open, from the share sheet (APP-006). */
        const val EXTRA_LOAD = "now.autodo.app.LOAD"
    }
}
