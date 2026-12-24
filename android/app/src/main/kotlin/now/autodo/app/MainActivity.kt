package now.autodo.app

import android.Manifest
import android.annotation.SuppressLint
import android.content.Intent
import android.graphics.Bitmap
import android.net.Uri
import android.net.http.SslError
import android.os.Bundle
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
import now.autodo.core.News
import now.autodo.core.Origins
import now.autodo.core.Pages
import now.autodo.core.Target
import now.autodo.core.Trust

/** The household's own autodo in a WebView, and nothing else (APP-002 to APP-005). */
class MainActivity : AppCompatActivity() {
    private lateinit var web: WebView
    private lateinit var reach: View
    private lateinit var target: Target
    private lateinit var screen: Screen
    private var pageColors: Bridge.Message.Colors? = null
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

    /** Android's own question about notifications; a yes turns them on (APP-009.f). */
    private val askNotifications = registerForActivityResult(ActivityResultContracts.RequestPermission()) { yes ->
        if (yes) turnOnNotifications()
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
        screen = Screen(this, R.layout.activity_main)
        web = findViewById(R.id.web)
        reach = findViewById(R.id.reach)
        findViewById<Button>(R.id.reach_again).setOnClickListener { web.reload() }
        findViewById<Button>(R.id.reach_change).setOnClickListener {
            startActivity(ConnectActivity.toType(this))
        }
        setUp()
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (web.canGoBack()) web.goBack() else finish()
            }
        })
        if (savedInstanceState == null) Papers.forget(this)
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

    override fun onResume() {
        super.onResume()
        // What the notification says is on the page now.
        Notifications.clear(this)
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
            ) { _, data, origin, isMainFrame, _ ->
                if (isMainFrame && Origins.of(origin.toString()) == target.origin) {
                    when (val message = Bridge.parse(data.data.orEmpty())) {
                        Bridge.Message.Phone -> startActivity(Intent(this, PhoneActivity::class.java))
                        is Bridge.Message.Colors -> follow(message)
                        null -> Unit
                    }
                }
            }
        }
        this.web.webViewClient = Client()
        this.web.webChromeClient = Chrome()
        this.web.setDownloadListener { url, _, _, _, _ -> fetch(url) }
    }

    /** The page's colours behind the phone's own bars; Out of reach has the app's own paper (APP-008). */
    private fun follow(colors: Bridge.Message.Colors) {
        pageColors = colors
        if (reach.visibility != View.VISIBLE) screen.paint(colors)
    }

    private inner class Client : WebViewClient() {
        override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
            val url = request.url.toString()
            if (Pages.isPaper(target.origin, url)) {
                fetch(url)
                return true
            }
            if (Origins.staysInApp(target.origin, url)) return false
            // Any other site opens in the phone's browser (APP-002.a).
            runCatching { startActivity(Intent(Intent.ACTION_VIEW, request.url)) }
            return true
        }

        override fun onPageStarted(view: WebView, url: String, favicon: Bitmap?) {
            mainFailed = false
        }

        override fun onPageFinished(view: WebView, url: String) {
            if (!mainFailed) {
                reach.visibility = View.GONE
                pageColors?.let { screen.paint(it) }
            }
            ShareActivity.resumeAfterLogin(this@MainActivity, url, target.origin)
            offerNotifications()
        }

        override fun doUpdateVisitedHistory(view: WebView, url: String, isReload: Boolean) {
            ShareActivity.resumeAfterLogin(this@MainActivity, url, target.origin)
            offerNotifications()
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

    /** Once the first page after the login has settled, Android asks its question, one time (APP-009.f). */
    private fun offerNotifications() {
        web.removeCallbacks(offer)
        web.postDelayed(offer, SETTLE_MS)
    }

    private val offer = Runnable {
        val saved = Phone.saved(this)
        if (isFinishing || mainFailed || !Notifications.androidAsks) return@Runnable
        if (!News.asksNow(target.origin, web.url, saved.asked, androidAsks = true)) return@Runnable
        saved.rememberAsked()
        askNotifications.launch(Manifest.permission.POST_NOTIFICATIONS)
    }

    private fun turnOnNotifications() = background.execute {
        val on = Notifications.turnOn(applicationContext)
        if (on != Notifications.On.DONE) runOnUiThread { toast(getString(R.string.news_on_failed)) }
    }

    private fun showOutOfReach() {
        mainFailed = true
        findViewById<TextView>(R.id.reach_body).text =
            getString(R.string.reach_body, Uri.parse(target.origin).host ?: target.origin)
        reach.visibility = View.VISIBLE
        screen.paint()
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

    /** Opens a paper in the phone's own app for it, and saves anything else in Downloads, with the page's session
     * (APP-005.b, c). */
    private fun fetch(url: String) {
        if (!Origins.staysInApp(target.origin, url)) {
            runCatching { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url))) }
            return
        }
        val saved = Phone.saved(this)
        toast(getString(R.string.opening), Toast.LENGTH_SHORT)
        background.execute {
            val fetched = runCatching { Papers.fetch(this, saved, url) }.getOrNull()
            runOnUiThread {
                when (fetched) {
                    is Papers.Fetched.Copy -> if (!Papers.open(this, fetched)) keepInDownloads(fetched)
                    is Papers.Fetched.Downloaded -> toast(getString(R.string.downloaded, fetched.name))
                    null -> toast(getString(R.string.open_failed, Pages.downloadName(null, url)))
                }
            }
        }
    }

    /** No app on this phone opens it: it goes to Downloads instead. */
    private fun keepInDownloads(copy: Papers.Fetched.Copy) {
        background.execute {
            val done = runCatching {
                copy.file.inputStream().use { Papers.save(this, copy.file.name, copy.mime, it) }
            }.isSuccess
            runOnUiThread {
                toast(getString(if (done) R.string.downloaded else R.string.open_failed, copy.file.name))
            }
        }
    }

    private fun toast(text: String, length: Int = Toast.LENGTH_LONG) = Toast.makeText(this, text, length).show()

    companion object {
        /** A page of the connected autodo to open, from the share sheet (APP-006). */
        const val EXTRA_LOAD = "now.autodo.app.LOAD"

        private const val SETTLE_MS = 1_500L
    }
}
