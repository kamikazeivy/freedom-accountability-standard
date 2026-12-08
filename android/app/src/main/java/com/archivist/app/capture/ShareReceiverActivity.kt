package com.archivist.app.capture

import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.lifecycle.lifecycleScope
import com.archivist.app.data.repository.ItemRepository
import com.archivist.app.sync.SyncScheduler
import dagger.hilt.android.AndroidEntryPoint
import kotlinx.coroutines.launch
import java.io.File
import javax.inject.Inject

/** Registered as a share target (see AndroidManifest.xml) so the user can
 * share a screenshot, photo, or document from any app straight into
 * Archivist. Copies the shared content into app storage, extracts GPS/time
 * from EXIF if present, and queues it for background upload — the share
 * sheet closes immediately, upload happens via WorkManager. */
@AndroidEntryPoint
class ShareReceiverActivity : ComponentActivity() {

    @Inject
    lateinit var repository: ItemRepository

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val uris: List<Uri> = when (intent?.action) {
            Intent.ACTION_SEND -> {
                val uri = if (Build.VERSION.SDK_INT >= 33) {
                    intent.getParcelableExtra(Intent.EXTRA_STREAM, Uri::class.java)
                } else {
                    @Suppress("DEPRECATION")
                    intent.getParcelableExtra(Intent.EXTRA_STREAM)
                }
                listOfNotNull(uri)
            }
            Intent.ACTION_SEND_MULTIPLE -> {
                if (Build.VERSION.SDK_INT >= 33) {
                    intent.getParcelableArrayListExtra(Intent.EXTRA_STREAM, Uri::class.java) ?: emptyList()
                } else {
                    @Suppress("DEPRECATION")
                    intent.getParcelableArrayListExtra<Uri>(Intent.EXTRA_STREAM) ?: emptyList()
                }
            }
            else -> emptyList()
        }

        if (uris.isEmpty()) {
            finish()
            return
        }

        lifecycleScope.launch {
            for (uri in uris) {
                handleSharedUri(uri)
            }
            SyncScheduler.scheduleUploadSync(this@ShareReceiverActivity)
            Toast.makeText(
                this@ShareReceiverActivity,
                "Added to Archivist — syncing in background",
                Toast.LENGTH_SHORT,
            ).show()
            finish()
        }
    }

    private suspend fun handleSharedUri(uri: Uri) {
        val mimeType = contentResolver.getType(uri) ?: "application/octet-stream"
        val kind = if (mimeType.startsWith("image/")) "screenshot" else "document"

        val localFile = File.createTempFile("archivist_share_", null, cacheDir)
        contentResolver.openInputStream(uri)?.use { input ->
            localFile.outputStream().use { output -> input.copyTo(output) }
        }

        val exif = if (mimeType.startsWith("image/")) GpsExifExtractor.extract(this, uri) else null

        repository.enqueueForUpload(
            localFilePath = localFile.absolutePath,
            kind = kind,
            source = "share_sheet",
            gpsLat = exif?.lat,
            gpsLon = exif?.lon,
            capturedAtEpochMs = exif?.capturedAtEpochMs,
        )
    }
}
