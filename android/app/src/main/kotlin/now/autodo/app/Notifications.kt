package now.autodo.app

import android.Manifest
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationChannelCompat
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import androidx.work.Constraints
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.NetworkType
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.Worker
import androidx.work.WorkerParameters
import java.util.concurrent.TimeUnit
import now.autodo.core.News
import now.autodo.core.Saved

/** Asks autodo whether something needs you and says so, never what (APP-009). */
class NewsWorker(context: Context, parameters: WorkerParameters) : Worker(context, parameters) {
    override fun doWork(): Result {
        Notifications.check(applicationContext)
        return Result.success()
    }
}

object Notifications {
    private const val WORK = "news"
    private const val CHANNEL = "news"
    private const val ID = 1

    /** Whether this Android has a question of its own about notifications (13 and later). */
    val androidAsks: Boolean get() = Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU

    /** Whether the phone's own settings let autodo show notifications. */
    fun allowed(context: Context): Boolean = NotificationManagerCompat.from(context).areNotificationsEnabled()

    /** What turning them on came to. */
    enum class On { DONE, LOGGED_OUT, FAILED }

    /** Adds this phone in Your profile with the app's session, keeps its key and starts asking. Not on the main
     * thread. */
    fun turnOn(context: Context): On {
        val saved = Phone.saved(context)
        val target = saved.target ?: return On.FAILED
        if (saved.newsKey != null) return On.DONE
        val (status, answer) = runCatching {
            val connection = Net.open(saved, News.phonesAddress(target.origin))
            connection.requestMethod = "POST"
            connection.doOutput = true
            connection.setRequestProperty("Content-Type", "application/json")
            connection.outputStream.use { it.write(News.newPhone(Build.MODEL).toByteArray()) }
            val status = connection.responseCode
            status to if (status == 200) connection.inputStream.bufferedReader().use { it.readText() } else ""
        }.getOrElse { return On.FAILED }
        if (status == 401) return On.LOGGED_OUT
        val (id, key) = News.added(answer) ?: return On.FAILED
        if (!saved.newsOn(target.origin, id, key)) return On.FAILED
        start(context)
        return On.DONE
    }

    /** Forgets the key and stops asking, and removes this phone in Your profile while there is a session for it.
     * Not on the main thread. */
    fun turnOff(context: Context) {
        val saved = Phone.saved(context)
        val target = saved.target
        val id = saved.phoneId
        saved.newsOff()
        stop(context)
        if (target == null || id == null) return
        runCatching {
            val connection = Net.open(saved, "${News.phonesAddress(target.origin)}/$id")
            connection.requestMethod = "DELETE"
            connection.responseCode
        }
    }

    private fun start(context: Context) {
        val online = Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build()
        val work = PeriodicWorkRequestBuilder<NewsWorker>(News.EVERY_MINUTES, TimeUnit.MINUTES)
            .setConstraints(online)
            .build()
        WorkManager.getInstance(context).enqueueUniquePeriodicWork(WORK, ExistingPeriodicWorkPolicy.UPDATE, work)
    }

    /** Stops asking and takes the notification away; also for another address (APP-009.g). */
    fun stop(context: Context) {
        WorkManager.getInstance(context).cancelUniqueWork(WORK)
        clear(context)
    }

    fun clear(context: Context) = NotificationManagerCompat.from(context).cancel(ID)

    fun check(context: Context) {
        val saved = Phone.saved(context)
        // The address first: when it changes in between, the key is gone and nothing is sent (APP-009.g).
        val target = saved.target ?: return
        val key = saved.newsKey ?: return
        settle(context, saved, key, ask(saved, News.address(target.origin), key))
    }

    /** The certificate is checked before anything is sent, and no session goes along (APP-009.d). */
    private fun ask(saved: Saved, url: String, key: String): News.Answer = runCatching {
        val connection = Net.open(saved, url, withSession = false)
        connection.setRequestProperty("Authorization", "Bearer $key")
        val status = connection.responseCode
        News.answer(status, if (status == 200) connection.inputStream.bufferedReader().use { it.readText() } else "")
    }.getOrDefault(News.Answer.None)

    internal fun settle(context: Context, saved: Saved, key: String, answer: News.Answer) {
        if (answer == News.Answer.None) return
        val next = News.next(saved.seen, answer)
        if (!saved.remember(key, next.seen, System.currentTimeMillis())) return
        when (val show = next.show) {
            is News.Show.Things -> say(
                context,
                context.resources.getQuantityString(R.plurals.news_things, show.count, show.count),
                context.getString(R.string.news_things_line),
            )
            News.Show.Locked -> say(
                context, context.getString(R.string.news_locked), context.getString(R.string.news_locked_line),
            )
            News.Show.Nothing -> clear(context)
            News.Show.Same -> Unit
            News.Show.Off -> {
                saved.newsOff()
                stop(context)
            }
        }
    }

    private fun say(context: Context, title: String, line: String) {
        if (androidAsks && ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) !=
            PackageManager.PERMISSION_GRANTED
        ) {
            return
        }
        val manager = NotificationManagerCompat.from(context)
        manager.createNotificationChannel(
            NotificationChannelCompat.Builder(CHANNEL, NotificationManagerCompat.IMPORTANCE_DEFAULT)
                .setName(context.getString(R.string.news_channel))
                .build(),
        )
        // Today, or the login while autodo is locked: the instance sends the start page there itself.
        val open = Intent(context, MainActivity::class.java)
            .putExtra(MainActivity.EXTRA_LOAD, "${Phone.target(context)?.origin}/")
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
        val tap = PendingIntent.getActivity(
            context, 0, open, PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
        )
        manager.notify(
            ID,
            NotificationCompat.Builder(context, CHANNEL)
                .setSmallIcon(R.drawable.ic_notification)
                .setColor(context.getColor(R.color.icon_ink))
                .setContentTitle(title)
                .setContentText(line)
                .setContentIntent(tap)
                .setAutoCancel(true)
                // It says nothing about the household, so a locked phone may show it.
                .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
                .build(),
        )
    }
}
