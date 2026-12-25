package now.autodo.core

import org.junit.Assert.assertEquals
import org.junit.Test
import java.io.File
import javax.xml.parsers.DocumentBuilderFactory

/** What the app's manifest tells Android's WebView. */
class ManifestTest {
    @Test
    @Spec("APP-002.c")
    fun the_web_view_tells_google_nothing() {
        val manifest = File("../app/src/main/AndroidManifest.xml")
        val tags = DocumentBuilderFactory.newInstance().newDocumentBuilder().parse(manifest)
            .getElementsByTagName("meta-data")
        val told = (0 until tags.length).associate {
            val tag = tags.item(it).attributes
            tag.getNamedItem("android:name").nodeValue to tag.getNamedItem("android:value")?.nodeValue
        }
        assertEquals("true", told["android.webkit.WebView.MetricsOptOut"])
        assertEquals("false", told["android.webkit.WebView.EnableSafeBrowsing"])
    }
}
