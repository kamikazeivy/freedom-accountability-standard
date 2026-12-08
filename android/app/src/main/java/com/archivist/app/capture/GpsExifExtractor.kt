package com.archivist.app.capture

import android.content.Context
import android.net.Uri
import androidx.exifinterface.media.ExifInterface
import java.text.SimpleDateFormat
import java.util.Locale

data class ExifResult(
    val lat: Double?,
    val lon: Double?,
    val capturedAtEpochMs: Long?,
)

/** Reads GPS + original-capture-time from an image's EXIF data at import time.
 * This is the only source of location Archivist uses — there is no live
 * device-location permission requested by this app (see AndroidManifest.xml). */
object GpsExifExtractor {

    private val exifDateFormat = SimpleDateFormat("yyyy:MM:dd HH:mm:ss", Locale.US)

    fun extract(context: Context, uri: Uri): ExifResult {
        return try {
            context.contentResolver.openInputStream(uri)?.use { stream ->
                val exif = ExifInterface(stream)
                val latLong = FloatArray(2)
                val hasLatLong = exif.getLatLong(latLong)

                val capturedAtEpochMs = exif.getAttribute(ExifInterface.TAG_DATETIME_ORIGINAL)
                    ?.let { runCatching { exifDateFormat.parse(it)?.time }.getOrNull() }

                ExifResult(
                    lat = if (hasLatLong) latLong[0].toDouble() else null,
                    lon = if (hasLatLong) latLong[1].toDouble() else null,
                    capturedAtEpochMs = capturedAtEpochMs,
                )
            } ?: ExifResult(null, null, null)
        } catch (_: Exception) {
            ExifResult(null, null, null)
        }
    }
}
