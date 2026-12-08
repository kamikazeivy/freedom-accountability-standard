package com.archivist.app.data.remote

import okhttp3.MultipartBody
import okhttp3.RequestBody
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.Multipart
import retrofit2.http.PATCH
import retrofit2.http.POST
import retrofit2.http.Part
import retrofit2.http.Path
import retrofit2.http.Query

/** Retrofit contract mirroring backend/app/api/*.py. Kept as one interface so
 * the client<->server contract lives in one place per platform. */
interface ArchivistApi {

    @POST("api/v1/auth/register")
    suspend fun register(@Body request: RegisterRequest)

    @POST("api/v1/auth/login")
    suspend fun login(@Body request: LoginRequest): TokenResponse

    @Multipart
    @POST("api/v1/items")
    suspend fun uploadItem(
        @Part file: MultipartBody.Part,
        @Part("kind") kind: RequestBody,
        @Part("source") source: RequestBody,
    ): ItemDetailDto

    @GET("api/v1/items")
    suspend fun listItems(@Query("kind") kind: String? = null): List<ItemSummaryDto>

    @GET("api/v1/items/{id}")
    suspend fun getItem(@Path("id") id: String): ItemDetailDto

    @PATCH("api/v1/items/{id}/tags")
    suspend fun updateTags(@Path("id") id: String, @Body request: TagUpdateRequest): ItemDetailDto

    @GET("api/v1/search")
    suspend fun search(@Query("q") query: String?, @Query("kind") kind: String? = null): List<ItemSummaryDto>

    @POST("api/v1/librarian/chat")
    suspend fun librarianChat(@Body request: LibrarianChatRequest): LibrarianChatResponse

    @Multipart
    @POST("api/v1/import/sms")
    suspend fun importSms(@Part file: MultipartBody.Part): List<ItemSummaryDto>

    @Multipart
    @POST("api/v1/import/call_log")
    suspend fun importCallLog(@Part file: MultipartBody.Part): List<ItemSummaryDto>
}
