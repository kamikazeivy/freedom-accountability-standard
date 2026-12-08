package com.archivist.app.data.local

import androidx.room.Dao
import androidx.room.Delete
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import androidx.room.Update
import kotlinx.coroutines.flow.Flow

@Dao
interface ItemDao {
    @Query("SELECT * FROM cached_items ORDER BY createdAt DESC")
    fun observeAll(): Flow<List<ItemEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertAll(items: List<ItemEntity>)
}

@Dao
interface PendingUploadDao {
    @Query("SELECT * FROM pending_uploads ORDER BY id ASC")
    suspend fun getAll(): List<PendingUploadEntity>

    @Insert
    suspend fun insert(entity: PendingUploadEntity): Long

    @Update
    suspend fun update(entity: PendingUploadEntity)

    @Delete
    suspend fun delete(entity: PendingUploadEntity)
}
