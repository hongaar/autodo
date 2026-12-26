package now.autodo.app

import android.Manifest
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.Canvas
import android.net.Uri
import android.os.Looper
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.EditText
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.core.graphics.Insets
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import java.io.ByteArrayInputStream
import java.io.File
import now.autodo.core.Bridge
import now.autodo.core.Connect
import now.autodo.core.Connected
import now.autodo.core.News
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

private const val HOME = "https://autodo.example-tailnet.ts.net"
private const val PHONE = "w390dp-h844dp-xhdpi"

/** Draws the app's own screens by day and by night, to look at in `build/screens`, and checks what a picture alone
 * would leave to the eye. */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [36], qualifiers = PHONE)
class ScreensTest {
    private fun night() = RuntimeEnvironment.setQualifiers("+night")

    private fun connectedPhone() {
        val target = (Connect.fromTyped(HOME) as Connected.To).target
        Phone.saved(RuntimeEnvironment.getApplication()).connect(target, null)
    }

    /** The screen with a status bar and a navigation bar of 24 and 48 dp, as a phone would give it. */
    private fun draw(activity: AppCompatActivity, name: String): Bitmap {
        // First what the window itself still has to do: it has no bars of its own, and would take these away again.
        shadowOf(Looper.getMainLooper()).idle()
        val decor = activity.window.decorView
        val insets = WindowInsetsCompat.Builder()
            .setInsets(WindowInsetsCompat.Type.statusBars(), Insets.of(0, 48, 0, 0))
            .setInsets(WindowInsetsCompat.Type.navigationBars(), Insets.of(0, 0, 0, 96))
            .build()
        val screen = activity.findViewById<ViewGroup>(android.R.id.content).getChildAt(0)
        ViewCompat.dispatchApplyWindowInsets(screen, insets)
        val width = View.MeasureSpec.makeMeasureSpec(780, View.MeasureSpec.EXACTLY)
        val height = View.MeasureSpec.makeMeasureSpec(1688, View.MeasureSpec.EXACTLY)
        decor.measure(width, height)
        decor.layout(0, 0, 780, 1688)
        val picture = Bitmap.createBitmap(780, 1688, Bitmap.Config.ARGB_8888)
        decor.draw(Canvas(picture))
        val file = File("build/screens/$name.png").apply { parentFile?.mkdirs() }
        file.outputStream().use { picture.compress(Bitmap.CompressFormat.PNG, 100, it) }
        return picture
    }

    private fun left(view: View): Int = IntArray(2).also { view.getLocationInWindow(it) }[0]

    @Test
    fun connect() {
        val activity = Robolectric.buildActivity(ConnectActivity::class.java).setup().get()
        draw(activity, "connect")
        val scan = activity.findViewById<Button>(R.id.connect_scan)
        assertEquals(activity.getColor(R.color.act_text), scan.currentTextColor)
        assertNull("words as written, not in capitals", scan.transformationMethod)
        assertEquals("the page keeps its margin next to the phone's bars", 48, left(scan))

        activity.findViewById<Button>(R.id.connect_type).performClick()
        activity.findViewById<EditText>(R.id.type_address).setText("http://autodo.example.com")
        activity.findViewById<Button>(R.id.type_go).performClick()
        draw(activity, "type-refused")
        val said = activity.findViewById<TextView>(R.id.type_status)
        assertTrue(said.text.startsWith("The address has to start with https://"))
        assertEquals(activity.getColor(R.color.stamp), said.currentTextColor)

        activity.findViewById<Button>(R.id.type_back).performClick()
        assertEquals(View.VISIBLE, activity.findViewById<View>(R.id.connect_page).visibility)
    }

    @Test
    fun connectAtNight() {
        night()
        draw(Robolectric.buildActivity(ConnectActivity::class.java).setup().get(), "connect-night")
    }

    @Test
    @Config(qualifiers = "nl-$PHONE")
    fun connectInDutch() {
        draw(Robolectric.buildActivity(ConnectActivity::class.java).setup().get(), "connect-nl")
    }

    private fun opensThePolicy(activity: AppCompatActivity, link: Int) {
        activity.findViewById<Button>(link).performClick()
        val opened = shadowOf(activity).nextStartedActivity
        assertEquals(Intent.ACTION_VIEW, opened.action)
        assertEquals("https://autodo.now/docs/privacy/", opened.dataString)
        assertNull("the phone picks the browser", opened.component)
    }

    @Test
    @Spec("APP-010.a")
    fun the_privacy_policy_opens_in_the_browser() {
        opensThePolicy(Robolectric.buildActivity(ConnectActivity::class.java).setup().get(), R.id.connect_policy)
        connectedPhone()
        opensThePolicy(Robolectric.buildActivity(PhoneActivity::class.java).setup().get(), R.id.phone_policy)
    }

    @Test
    fun outOfReach() {
        val activity = Robolectric.buildActivity(ConnectActivity::class.java).setup().get()
        val screen = Screen(activity, R.layout.view_reach)
        activity.findViewById<TextView>(R.id.reach_body).text =
            activity.getString(R.string.reach_body, "autodo.example-tailnet.ts.net")
        val own = draw(activity, "out-of-reach")
        assertEquals(activity.getColor(R.color.paper), own.getPixel(390, 10))

        // The strips behind the phone's bars take the page's colours (APP-008).
        screen.paint(Bridge.Message.Colors("#cff3dd", "#1f2dba"))
        val followed = draw(activity, "bars")
        assertEquals(0xFFCFF3DD.toInt(), followed.getPixel(390, 10))
        assertEquals(0xFF1F2DBA.toInt(), followed.getPixel(390, 1680))
    }

    private fun share(): ShareActivity {
        connectedPhone()
        val uri = Uri.parse("content://com.example.files/scan-0412.pdf")
        val resolver = RuntimeEnvironment.getApplication().contentResolver
        shadowOf(resolver).registerInputStream(uri, ByteArrayInputStream(ByteArray(240_000)))
        val intent = Intent(Intent.ACTION_SEND).setType("application/pdf").putExtra(Intent.EXTRA_STREAM, uri)
        val activity = Robolectric.buildActivity(ShareActivity::class.java, intent).setup().get()
        val put = activity.findViewById<Button>(R.id.share_put)
        repeat(100) {
            shadowOf(Looper.getMainLooper()).idle()
            if (!put.isEnabled) Thread.sleep(20)
        }
        assertTrue(put.isEnabled)
        return activity
    }

    @Test
    fun share_a_file() {
        val activity = share()
        draw(activity, "share")
        assertEquals("scan-0412.pdf", activity.findViewById<TextView>(R.id.share_name).text.toString())
        assertEquals(48, left(activity.findViewById(R.id.share_put)))

        activity.findViewById<View>(R.id.share_ask).visibility = View.GONE
        activity.findViewById<View>(R.id.share_done).visibility = View.VISIBLE
        draw(activity, "share-done")
    }

    @Test
    fun shareAtNight() {
        night()
        draw(share(), "share-night")
    }

    private fun thisPhone(name: String) {
        connectedPhone()
        val activity = Robolectric.buildActivity(PhoneActivity::class.java).setup().get()
        activity.findViewById<TextView>(R.id.phone_user).text = activity.getString(R.string.phone_logged_in, "alex")
        activity.findViewById<Button>(R.id.phone_log_out).isEnabled = true
        assertEquals(HOME, activity.findViewById<TextView>(R.id.phone_address).text.toString())
        draw(activity, name)
    }

    @Test
    fun thisPhone() = thisPhone("this-phone")

    @Test
    fun thisPhoneWithNotifications() {
        connectedPhone()
        val app = RuntimeEnvironment.getApplication()
        shadowOf(app).grantPermissions(Manifest.permission.POST_NOTIFICATIONS)
        val saved = Phone.saved(app)
        saved.newsOn(HOME, "phone-1", "synthetic")
        saved.remember("synthetic", News.Seen(emptySet()), 1_798_100_000_000)
        val activity = Robolectric.buildActivity(PhoneActivity::class.java).setup().get()
        val line = activity.findViewById<TextView>(R.id.phone_notices).text
        assertTrue(line.toString(), line.startsWith("On. I look every 15 minutes") && "last answered on" in line)
        assertEquals("Turn off", activity.findViewById<Button>(R.id.phone_notices_act).text.toString())
        draw(activity, "this-phone-notifications")
    }

    @Test
    fun thisPhoneAtNight() {
        night()
        thisPhone("this-phone-night")
    }
}
