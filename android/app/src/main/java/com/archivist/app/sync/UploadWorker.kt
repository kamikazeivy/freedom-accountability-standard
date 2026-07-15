package com.archivist.app.sync

import android.content.Context
import androidx.hilt.work.HiltWorker
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import com.archivist.app.data.local.PendingUploadDao
import com.archivist.app.data.remote.ArchivistApi
import dagger.assisted.Assisted
import dagger.assisted.AssistedInject
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.MultipartBody
import okhttp3.RequestBody.Companion.asRequestBody
import okhttp3.RequestBody.Companion.toRequestBody
import java.io.File

/** Drains the pending-upload queue (written by capture/* on capture, before
 * any network call happens) with resumable, retry-with-backoff semantics via
 * WorkManager's own constraint/retry system. Capture always succeeds offline;
 * this is what makes the network call once connectivity is available. */
@HiltWorker
class UploadWorker @AssistedInject constructor(
    @Assisted context: Context,
    @Assisted params: WorkerParameters,
    private val api: ArchivistApi,
    private val pendingUploadDao: PendingUploadDao,
) : CoroutineWorker(context, params) {

    override suspend fun doWork(): Result {
        val pending = pendingUploadDao.getAll()
        if (pending.isEmpty()) return Result.success()

        var anyFailure = false

        for (entry in pending) {
            val file = File(entry.localFilePath)
            if (!file.exists()) {
                pendingUploadDao.delete(entry)
                continue
            }

            try {
                val mimeType = guessMimeType(file.name)
                val filePart = MultipartBody.Part.createFormData(
                    "file",
                    file.name,
                    file.asRequestBody(mimeType.toMediaTypeOrNull()),
                )
                api.uploadItem(
                    file = filePart,
                    kind = entry.kind.toRequestBody("text/plain".toMediaTypeOrNull()),
                    source = entry.source.toRequestBody("text/plain".toMediaTypeOrNull()),
                )
                pendingUploadDao.delete(entry)
                file.delete()
            } catch (exception: Exception) {
                anyFailure = true
                pendingUploadDao.update(
                    entry.copy(attempts = entry.attempts + 1, lastError = exception.message)
                )
            }
        }

        return if (anyFailure) Result.retry() else Result.success()
    }

    private fun guessMimeType(fileName: String): String = when {
        fileName.endsWith(".png", true) -> "image/png"
        fileName.endsWith(".jpg", true) || fileName.endsWith(".jpeg", true) -> "image/jpeg"
        fileName.endsWith(".pdf", true) -> "application/pdf"
        else -> "application/octet-stream"
    }
}
