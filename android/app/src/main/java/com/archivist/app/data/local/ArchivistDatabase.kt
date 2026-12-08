package com.archivist.app.data.local

import androidx.room.Database
import androidx.room.RoomDatabase

@Database(
    entities = [ItemEntity::class, PendingUploadEntity::class],
    version = 1,
    exportSchema = false,
)
abstract class ArchivistDatabase : RoomDatabase() {
    abstract fun itemDao(): ItemDao
    abstract fun pendingUploadDao(): PendingUploadDao
}
