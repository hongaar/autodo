package now.autodo.app

import android.Manifest
import android.app.Application
import android.app.Notification
import android.app.NotificationManager
import androidx.work.testing.WorkManagerTestInitHelper
import now.autodo.core.News
import now.autodo.core.Saved
import now.autodo.core.Target
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config

private const val HOME = "https://autodo.example-tailnet.ts.net"
private const val KEY = "synthetic"

/** What the phone shows after each answer, on Android itself (APP-009). */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [36])
class NotificationsTest {
    private val app: Application = RuntimeEnvironment.getApplication()
    private val saved: Saved get() = Phone.saved(app)

    @Before
    fun on() {
        WorkManagerTestInitHelper.initializeTestWorkManager(app)
        saved.connect(Target(HOME, null), null)
        saved.newsOn(HOME, "phone-1", KEY)
        shadowOf(app).grantPermissions(Manifest.permission.POST_NOTIFICATIONS)
    }

    private fun answer(answer: News.Answer) = Notifications.settle(app, saved, KEY, answer)

    private fun waiting(vararg marks: String) = answer(News.Answer.Waiting(marks.toSet()))

    private fun shown(): Notification? =
        shadowOf(app.getSystemService(NotificationManager::class.java)).allNotifications.singleOrNull()

    private fun title(): String? = shown()?.extras?.getString(Notification.EXTRA_TITLE)

    @Test
    fun something_new() {
        waiting("a1")
        assertNull("what waited already is no news", shown())
        waiting("a1", "b2")
        assertEquals("2 things need you", title())
        val tap = shadowOf(shown()!!.contentIntent).savedIntent
        assertEquals(MainActivity::class.java.name, tap.component?.className)
        assertEquals("$HOME/", tap.getStringExtra(MainActivity.EXTRA_LOAD))
        waiting()
        assertNull(shown())
        waiting("c3")
        assertEquals("1 thing needs you", title())
    }

    @Test
    fun locked() {
        answer(News.Answer.Locked)
        assertEquals("autodo is locked", title())
        waiting("a1")
        assertNull(shown())
    }

    @Test
    fun removed() {
        waiting()
        waiting("a1")
        answer(News.Answer.Removed)
        assertNull(shown())
        assertNull(saved.newsKey)
        assertEquals(HOME, saved.target?.origin)
    }

    @Test
    fun without_the_phones_permission_nothing_shows() {
        shadowOf(app).denyPermissions(Manifest.permission.POST_NOTIFICATIONS)
        waiting()
        waiting("a1")
        assertNull(shown())
    }
}
