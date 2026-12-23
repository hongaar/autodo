package now.autodo.app

import android.content.ActivityNotFoundException
import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.provider.MediaStore
import androidx.core.content.FileProvider
import java.io.File
import java.io.InputStream
import now.autodo.core.Pages
import now.autodo.core.Saved

/** Files of the connected autodo, fetched with the page's session: opened in the phone's own app, or saved (APP-005). */
object Papers {
    sealed interface Fetched {
        /** The app's own copy of a paper, to open. */
        data class Copy(val file: File, val mime: String) : Fetched

        /** Saved in Downloads under [name]. */
        data class Downloaded(val name: String) : Fetched
    }

    private fun folder(context: Context) = File(context.cacheDir, "papers")

    /** Forgets the copies of opened papers: only the last one is kept, and none past a log out. */
    fun forget(context: Context) {
        folder(context).deleteRecursively()
    }

    fun fetch(context: Context, saved: Saved, url: String): Fetched {
        val connection = Net.open(saved, url)
        if (connection.responseCode != 200) error("HTTP ${connection.responseCode}")
        val disposition = connection.getHeaderField("Content-Disposition")
        val mime = connection.contentType?.substringBefore(';')?.trim() ?: "application/octet-stream"
        val name = Pages.withExtension(Pages.downloadName(disposition, url), mime)
        connection.inputStream.use { input ->
            if (!Pages.opens(disposition)) {
                save(context, name, mime, input)
                return Fetched.Downloaded(name)
            }
            forget(context)
            val file = File(folder(context).apply { mkdirs() }, name)
            file.outputStream().use { input.copyTo(it) }
            return Fetched.Copy(file, mime)
        }
    }

    /** Opens a copy in the phone's own app for it, which may only read this one file; `false` when there is none. */
    fun open(context: Context, copy: Fetched.Copy): Boolean {
        val uri = FileProvider.getUriForFile(context, "${context.packageName}.files", copy.file)
        val view = Intent(Intent.ACTION_VIEW)
            .setDataAndType(uri, copy.mime)
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        return try {
            context.startActivity(view)
            true
        } catch (_: ActivityNotFoundException) {
            false
        }
    }

    fun save(context: Context, name: String, mime: String, input: InputStream) {
        val values = ContentValues().apply {
            put(MediaStore.Downloads.DISPLAY_NAME, name)
            put(MediaStore.Downloads.MIME_TYPE, mime)
            put(MediaStore.Downloads.IS_PENDING, 1)
        }
        val resolver = context.contentResolver
        val item = resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values) ?: error("no Downloads")
        resolver.openOutputStream(item).use { out -> input.copyTo(requireNotNull(out)) }
        values.clear()
        values.put(MediaStore.Downloads.IS_PENDING, 0)
        resolver.update(item, values, null, null)
    }
}
