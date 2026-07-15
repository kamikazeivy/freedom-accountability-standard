package com.archivist.app.data.local

import androidx.room.Entity
import androidx.room.PrimaryKey

/** Local cache of item metadata, so the library screen has something to show
 * offline. Source of truth for content is always the backend. */
@Entity(tableName = "cached_items")
data class ItemEntity(
    @PrimaryKey val id: String,
    val kind: String,
    val originalFilename: String?,
    val status: String,
    val capturedAt: String?,
    val createdAt: String,
    val visionCaption: String?,
)

/** A file waiting to be uploaded — written immediately on capture/import so
 * nothing is lost if the app is killed before a network call completes;
 * drained by [com.archivist.app.sync.UploadWorker]. */
@Entity(tableName = "pending_uploads")
data class PendingUploadEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val localFilePath: String,
    val kind: String,
    val source: String,
    val gpsLat: Double? = null,
    val gpsLon: Double? = null,
    val capturedAtEpochMs: Long? = null,
    val attempts: Int = 0,
    val lastError: String? = null,
)
