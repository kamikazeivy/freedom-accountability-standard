package com.archivist.app.data.remote

import com.squareup.moshi.JsonClass

@JsonClass(generateAdapter = true)
data class TagDto(val id: String, val name: String, val origin: String)

@JsonClass(generateAdapter = true)
data class LinkDto(
    val id: String,
    val to_item_id: String,
    val relation: String,
    val confidence: Double?,
    val origin: String,
)

@JsonClass(generateAdapter = true)
data class ItemSummaryDto(
    val id: String,
    val kind: String,
    val original_filename: String?,
    val status: String,
    val captured_at: String?,
    val created_at: String,
)

@JsonClass(generateAdapter = true)
data class ItemDetailDto(
    val id: String,
    val kind: String,
    val original_filename: String?,
    val status: String,
    val captured_at: String?,
    val created_at: String,
    val mime_type: String?,
    val gps_lat: Double?,
    val gps_lon: Double?,
    val ocr_text: String?,
    val vision_caption: String?,
    val tags: List<TagDto> = emptyList(),
    val links: List<LinkDto> = emptyList(),
)

@JsonClass(generateAdapter = true)
data class TagUpdateRequest(val add: List<String> = emptyList(), val remove: List<String> = emptyList())

@JsonClass(generateAdapter = true)
data class LibrarianChatRequest(val message: String, val conversation_id: String? = null)

@JsonClass(generateAdapter = true)
data class CitationDto(val item_id: String, val snippet: String)

@JsonClass(generateAdapter = true)
data class LibrarianChatResponse(
    val answer: String,
    val citations: List<CitationDto>,
    val conversation_id: String,
)

@JsonClass(generateAdapter = true)
data class LoginRequest(val email: String, val password: String)

@JsonClass(generateAdapter = true)
data class RegisterRequest(val email: String, val password: String)

@JsonClass(generateAdapter = true)
data class TokenResponse(val access_token: String, val token_type: String = "bearer")
