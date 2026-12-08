package com.archivist.app.capture

import android.content.Context
import android.net.Uri
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.MultipartBody
import okhttp3.RequestBody.Companion.asRequestBody
import java.io.File

/** Turns a user-picked SMS Backup & Restore XML or call-log CSV file into a
 * multipart upload part. This app never requests READ_SMS or READ_CALL_LOG —
 * the user exports from their phone's own backup tooling and picks the
 * resulting file here (see docs/ARCHITECTURE.md). */
object SmsCallLogImporter {

    fun uriToMultipart(context: Context, uri: Uri, partName: String, mimeType: String): MultipartBody.Part {
        val fileName = queryDisplayName(context, uri) ?: "import"
        val tempFile = File.createTempFile("archivist_import_", "_$fileName", context.cacheDir)
        context.contentResolver.openInputStream(uri)?.use { input ->
            tempFile.outputStream().use { output -> input.copyTo(output) }
        }
        val body = tempFile.asRequestBody(mimeType.toMediaTypeOrNull())
        return MultipartBody.Part.createFormData(partName, fileName, body)
    }

    private fun queryDisplayName(context: Context, uri: Uri): String? {
        val projection = arrayOf(android.provider.OpenableColumns.DISPLAY_NAME)
        context.contentResolver.query(uri, projection, null, null, null)?.use { cursor ->
            if (cursor.moveToFirst()) {
                val index = cursor.getColumnIndex(android.provider.OpenableColumns.DISPLAY_NAME)
                if (index >= 0) return cursor.getString(index)
            }
        }
        return null
    }
}
