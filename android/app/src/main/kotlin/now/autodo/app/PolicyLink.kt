package now.autodo.app

import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.view.View
import androidx.annotation.IdRes

private const val POLICY = "https://autodo.now/docs/privacy/"

/** The Privacy policy link: the page opens in the phone's browser, the app itself loads nothing from it (APP-010). */
fun Activity.policyLink(@IdRes link: Int) {
    findViewById<View>(link).setOnClickListener {
        runCatching { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(POLICY))) }
    }
}
