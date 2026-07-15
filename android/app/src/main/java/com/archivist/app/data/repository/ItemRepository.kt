package com.archivist.app.data.repository

import com.archivist.app.data.local.ItemDao
import com.archivist.app.data.local.ItemEntity
import com.archivist.app.data.local.PendingUploadDao
import com.archivist.app.data.local.PendingUploadEntity
import com.archivist.app.data.remote.ArchivistApi
import com.archivist.app.data.remote.ItemDetailDto
import com.archivist.app.data.remote.ItemSummaryDto
import com.archivist.app.data.remote.LibrarianChatRequest
import com.archivist.app.data.remote.LibrarianChatResponse
import kotlinx.coroutines.flow.Flow
import okhttp3.MultipartBody
import javax.inject.Inject
import javax.inject.Singleton

/** Single source of truth the UI reads from: local Room cache for instant/offline
 * display, backed by network calls that refresh it. Capture surfaces write
 * straight to [PendingUploadDao]; they never call the network directly, so
 * capture always succeeds even with no connectivity. */
@Singleton
class ItemRepository @Inject constructor(
    private val api: ArchivistApi,
    private val itemDao: ItemDao,
    private val pendingUploadDao: PendingUploadDao,
) {
    fun observeLibrary(): Flow<List<ItemEntity>> = itemDao.observeAll()

    suspend fun refreshLibrary() {
        val remote = api.listItems()
        itemDao.upsertAll(
            remote.map {
                ItemEntity(
                    id = it.id,
                    kind = it.kind,
                    originalFilename = it.original_filename,
                    status = it.status,
                    capturedAt = it.captured_at,
                    createdAt = it.created_at,
                    visionCaption = null,
                )
            }
        )
    }

    suspend fun getItemDetail(id: String): ItemDetailDto = api.getItem(id)

    suspend fun search(query: String, kind: String? = null) = api.search(query, kind)

    suspend fun askLibrarian(message: String, conversationId: String?): LibrarianChatResponse =
        api.librarianChat(LibrarianChatRequest(message = message, conversation_id = conversationId))

    /** SMS/call-log exports are one-shot, user-initiated imports (not routine
     * capture), so they go straight to the dedicated import endpoints rather
     * than through the generic upload queue. Parsing happens server-side
     * (backend/app/pipeline/sms_call_import.py) so there's one parser to
     * maintain, not one per platform. */
    suspend fun importSmsExport(file: MultipartBody.Part): List<ItemSummaryDto> = api.importSms(file)

    suspend fun importCallLogExport(file: MultipartBody.Part): List<ItemSummaryDto> = api.importCallLog(file)

    /** Queues a captured/imported file for background upload; returns immediately. */
    suspend fun enqueueForUpload(
        localFilePath: String,
        kind: String,
        source: String,
        gpsLat: Double? = null,
        gpsLon: Double? = null,
        capturedAtEpochMs: Long? = null,
    ) {
        pendingUploadDao.insert(
            PendingUploadEntity(
                localFilePath = localFilePath,
                kind = kind,
                source = source,
                gpsLat = gpsLat,
                gpsLon = gpsLon,
                capturedAtEpochMs = capturedAtEpochMs,
            )
        )
    }
}
