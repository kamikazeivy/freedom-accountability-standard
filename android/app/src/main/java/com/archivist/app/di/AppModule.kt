package com.archivist.app.di

import android.content.Context
import androidx.room.Room
import com.archivist.app.BuildConfig
import com.archivist.app.data.local.ArchivistDatabase
import com.archivist.app.data.local.ItemDao
import com.archivist.app.data.local.PendingUploadDao
import com.archivist.app.data.remote.ArchivistApi
import com.squareup.moshi.Moshi
import com.squareup.moshi.kotlin.reflect.KotlinJsonAdapterFactory
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.android.qualifiers.ApplicationContext
import dagger.hilt.components.SingletonComponent
import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Retrofit
import retrofit2.converter.moshi.MoshiConverterFactory
import javax.inject.Singleton

/** Backend base URL is a build-time / user setting, not hardcoded to a
 * specific host — this is a self-hosted backend, there is no default
 * Archivist cloud to point at. Configure via BuildConfig.ARCHIVIST_BASE_URL
 * (see app/build.gradle.kts buildConfigField, added per-deployment) or wire
 * a settings screen that persists it — left for the follow-up pass along
 * with the auth/login UI. */
@Module
@InstallIn(SingletonComponent::class)
object AppModule {

    @Provides
    @Singleton
    fun provideMoshi(): Moshi = Moshi.Builder().add(KotlinJsonAdapterFactory()).build()

    @Provides
    @Singleton
    fun provideOkHttpClient(): OkHttpClient {
        val logging = HttpLoggingInterceptor().apply {
            level = if (BuildConfig.DEBUG) HttpLoggingInterceptor.Level.BASIC else HttpLoggingInterceptor.Level.NONE
        }
        return OkHttpClient.Builder().addInterceptor(logging).build()
    }

    @Provides
    @Singleton
    fun provideRetrofit(moshi: Moshi, client: OkHttpClient): Retrofit =
        Retrofit.Builder()
            .baseUrl(BuildConfig.ARCHIVIST_BASE_URL)
            .client(client)
            .addConverterFactory(MoshiConverterFactory.create(moshi))
            .build()

    @Provides
    @Singleton
    fun provideArchivistApi(retrofit: Retrofit): ArchivistApi = retrofit.create(ArchivistApi::class.java)

    @Provides
    @Singleton
    fun provideDatabase(@ApplicationContext context: Context): ArchivistDatabase =
        Room.databaseBuilder(context, ArchivistDatabase::class.java, "archivist.db").build()

    @Provides
    fun provideItemDao(db: ArchivistDatabase): ItemDao = db.itemDao()

    @Provides
    fun providePendingUploadDao(db: ArchivistDatabase): PendingUploadDao = db.pendingUploadDao()
}
