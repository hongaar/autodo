package now.autodo.app

import android.graphics.Color
import android.view.View
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.widget.LinearLayout
import androidx.activity.SystemBarStyle
import androidx.activity.enableEdgeToEdge
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import now.autodo.core.Bridge

/**
 * An activity's layout between two strips that lie behind the phone's status bar and its navigation bar (or the
 * keyboard). The strips take the colour of what is next to them, so the page seems to run on (APP-008).
 */
class Screen(private val activity: AppCompatActivity, layout: Int) {
    private val top = View(activity)
    private val bottom = View(activity)

    init {
        // See-through system bars, on every Android version: the strips below give them their colour.
        val clear = SystemBarStyle.light(Color.TRANSPARENT, Color.TRANSPARENT)
        activity.enableEdgeToEdge(clear, clear)
        val column = LinearLayout(activity).apply { orientation = LinearLayout.VERTICAL }
        column.addView(top, LinearLayout.LayoutParams(MATCH_PARENT, 0))
        val content = activity.layoutInflater.inflate(layout, column, false)
        column.addView(content, LinearLayout.LayoutParams(MATCH_PARENT, 0, 1f))
        column.addView(bottom, LinearLayout.LayoutParams(MATCH_PARENT, 0))
        activity.setContentView(column)
        ViewCompat.setOnApplyWindowInsetsListener(column) { _, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout())
            val keyboard = insets.getInsets(WindowInsetsCompat.Type.ime())
            column.setPadding(bars.left, 0, bars.right, 0)
            top.setHeight(bars.top)
            bottom.setHeight(maxOf(bars.bottom, keyboard.bottom))
            WindowInsetsCompat.CONSUMED
        }
        paint()
    }

    /** The app's own paper, by day or by night. */
    fun paint() {
        val paper = "#%06x".format(ContextCompat.getColor(activity, R.color.paper) and 0xFFFFFF)
        paint(Bridge.Message.Colors(paper, paper))
    }

    fun paint(colors: Bridge.Message.Colors) {
        top.setBackgroundColor(Color.parseColor(colors.top))
        bottom.setBackgroundColor(Color.parseColor(colors.bottom))
        WindowCompat.getInsetsController(activity.window, activity.window.decorView).apply {
            isAppearanceLightStatusBars = Bridge.isLight(colors.top)
            isAppearanceLightNavigationBars = Bridge.isLight(colors.bottom)
        }
    }

    private fun View.setHeight(height: Int) {
        layoutParams = layoutParams.apply { this.height = height }
    }
}
