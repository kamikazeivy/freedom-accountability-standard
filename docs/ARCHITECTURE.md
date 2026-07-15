# Archivist — Architecture

Status: Draft v0.1
Scope decisions locked in for this pass:

- **Platform:** Android native (Kotlin, Jetpack Compose). No iOS — iOS has no API for third-party SMS/call-log access, so a "native SMS/call log capture" feature cannot exist there under any implementation.
- **SMS / call logs:** not captured live. Android restricts live SMS/call-log read access to whichever single app is the user's *default* SMS or Phone app, which is a separate, heavier commitment (becoming the user's daily driver messaging app) than this project takes on. Instead, Archivist **imports** SMS/call-log exports the user generates with their phone's own backup/export tools (common formats: XML from SMS Backup & Restore, CSV/vCard-style call log exports). This works today, needs no special Play Store review, and needs no invasive permission grant.
- **Backend:** self-hosted (FastAPI + Postgres/pgvector + S3-compatible object storage), not a pure on-device or Drive-as-database design. A Google Drive mirror is an optional backup target, not the system of record.
- **Deliverable for this pass:** architecture + project scaffold, not a finished production app. Pipeline stubs are wired end-to-end with one real implementation path (Claude for OCR/vision tagging/embeddings/librarian chat) so the shape is provable, not just diagrammed.

---

## 1. What this system does

A personal, self-hosted archive that ingests documents, screenshots, photos, recordings, emails (via provider API), GPS-tagged media, and manually-imported SMS/call-log exports, and:

1. Extracts text (OCR) and visual content (image/vision description) from everything.
2. Auto-tags items using an LLM, and lets the user add/edit tags manually.
3. Generates embeddings for semantic search alongside full-text search.
4. Builds a **hyperlink graph** between items (e.g., a screenshot of a receipt linked to the email that contains the order confirmation, linked to the GPS location of the store).
5. Exposes a chat-based **AI Librarian** that answers questions against the archive using retrieval-augmented generation, citing/linking the source items it used.
6. Mirrors the raw files to a cloud drive (Google Drive) as a backup target — the backend + object storage is the system of record.

## 2. Non-goals (explicit, not silent)

- No live/background SMS or call-log capture. Import-only, by design (see above).
- No iOS client in this pass.
- No behavioral profiling, hidden scoring, or telemetry beyond what the user can see in their own account — logs exist for the user's own accountability/search, not for a third party to observe them.
- Not a multi-tenant SaaS in this pass — single-user or small-household self-hosting, auth exists but there's no billing/plan tier system.

## 3. High-level flow

```
[ Android client ]
   capture/import (share sheet, file picker, GPS EXIF, SMS/call CSV/XML import, Gmail OAuth import)
        |
        v  (chunked upload, resumable)
[ Backend: Ingest API ] --> [ Object storage (S3/R2/MinIO) ]  (raw file, immutable)
        |
        v  (enqueue job)
[ Worker queue (Redis + RQ) ]
        |
        v
[ Processing pipeline ]
   - file type sniff
   - OCR (documents/screenshots)
   - vision tagging/caption (photos, screenshots)
   - metadata extraction (EXIF GPS/time, email headers, SMS/call fields)
   - LLM auto-tagging
   - embedding generation (pgvector)
   - cross-item linker (graph edges)
        |
        v
[ Postgres: items, tags, links, embeddings (pgvector), ledger ]
        |
        v
[ Backend: Search API / Librarian API ] <----> [ Android client: Library / Search / Librarian chat UI ]
        |
        v (optional, async)
[ Google Drive mirror job ] --> user's Drive (backup copy of raw files, organized by date/type)
```

## 4. Backend

Stack: **FastAPI** (Python 3.11+), **Postgres 16 + pgvector**, **S3-compatible object storage** (works with AWS S3, Cloudflare R2, or local MinIO for dev), **Redis + RQ** for the job queue, **Anthropic API (Claude)** for OCR/vision tagging/auto-tagging/librarian chat + embeddings.

Directory layout (`/backend`):

```
backend/
  app/
    main.py                  FastAPI app, router registration
    core/
      config.py               env-driven settings
      security.py              JWT auth, password hashing
    db/
      session.py               SQLAlchemy engine/session
      models.py                 ORM models: User, Item, Tag, ItemTag, Link, LedgerEntry, Job
    schemas/
      item.py, tag.py, link.py, librarian.py     Pydantic request/response models
    api/
      routes_auth.py            register/login, JWT issuance
      routes_ingest.py          upload endpoint, enqueue processing job
      routes_items.py           browse/get/update tags/manual links
      routes_search.py          full-text + semantic + tag-filtered search
      routes_librarian.py       RAG chat endpoint
      routes_drive.py           trigger/status of Drive mirror backup
    pipeline/
      dispatch.py               routes a Job to the right extractor by item type
      ocr.py                    document/screenshot OCR via Claude vision
      vision_tagging.py         photo captioning + auto-tags via Claude vision
      exif_gps.py                EXIF GPS/timestamp extraction
      sms_call_import.py         parses SMS Backup & Restore XML + call log CSV
      email_import.py            Gmail message -> Item (via user-supplied OAuth token)
      embeddings.py               text -> pgvector embedding
      linker.py                   heuristic + embedding-similarity cross-item linking
    workers/
      worker.py                  RQ worker entrypoint
  alembic/                       migrations
  docker-compose.yml             postgres+pgvector, redis, minio, backend, worker
  Dockerfile
  requirements.txt
  .env.example
  README.md
```

### 4.1 Data model (core tables)

- **users** — id, email, password_hash, created_at
- **items** — id, user_id, kind (`document|screenshot|photo|recording|email|sms_export|call_log_export`), storage_key (object storage path), original_filename, mime_type, captured_at, gps_lat, gps_lon, ocr_text, vision_caption, source (`upload|share_sheet|gmail_import|manual_import`), status (`pending|processing|ready|failed`), created_at
- **tags** — id, user_id, name (unique per user)
- **item_tags** — item_id, tag_id, origin (`ai|user`) — kept separate so AI-suggested tags are visibly distinguishable from user-applied ones (Transparency by Default: nothing silently blended)
- **item_embeddings** — item_id, embedding (`vector(1536)`, pgvector), model_version
- **links** — id, from_item_id, to_item_id, relation (`same_event|same_entity|references|location_match|manual`), confidence, origin (`ai|user`)
- **jobs** — id, item_id, job_type, status, error, attempts, created_at, updated_at
- **ledger_entries** — id, item_id, action, origin (`system|ai|user`), reason, before_hash, after_hash, created_at — an append-only audit trail of what happened to each item (tags added/removed, links created, OCR run, etc.), directly mirroring this repo's own Transformation Ledger principle: nothing touches an item without leaving a footprint.

### 4.2 Ingestion API (sketch)

```
POST /api/v1/items                 multipart upload -> stores raw file in object storage, creates Item(status=pending), enqueues extract job
GET  /api/v1/items/{id}             item detail incl. tags, links, ocr_text, vision_caption
PATCH /api/v1/items/{id}/tags        add/remove user tags
POST /api/v1/items/{id}/links        create a manual link to another item
GET  /api/v1/search?q=&tag=&kind=&near=lat,lon,radius     hybrid full-text + vector + filter search
POST /api/v1/librarian/chat          { message, conversation_id } -> RAG answer with cited item ids/links
POST /api/v1/import/sms              upload SMS Backup & Restore XML -> creates one Item per thread + linked message-level ledger entries
POST /api/v1/import/call_log         upload call log CSV -> creates Items
POST /api/v1/import/gmail            OAuth token -> pulls messages matching a query, creates Items
POST /api/v1/drive/mirror            trigger a backup mirror pass to the user's Google Drive
```

### 4.3 Processing pipeline

Each item type routes through `pipeline/dispatch.py` to the right extractor(s):

| Item kind | OCR | Vision caption/tags | GPS extraction | Notes |
|---|---|---|---|---|
| document (PDF/DOCX) | yes | no | no | text extraction + Claude OCR fallback for scanned pages |
| screenshot | yes | yes | no | OCR text + "what app/what is this" caption |
| photo | optional | yes | yes (EXIF) | vision caption + auto-tags; GPS pulled from EXIF if present |
| recording (audio) | transcription | no | yes (if tagged at capture time) | transcription via Claude audio-capable path or a dedicated ASR step |
| email | n/a (text native) | no | no | subject/body/attachments become searchable text; attachments become child Items |
| sms_export / call_log_export | n/a (structured) | no | no | parsed into per-thread/per-call Items, timestamps preserved verbatim |

After extraction, `embeddings.py` embeds the combined text (ocr_text + vision_caption + subject/body) and stores it in `item_embeddings`. `linker.py` then looks for candidate links: same GPS within a radius + close in time, shared extracted entities (phone numbers, names, order numbers) between an email and an SMS/photo, or high cosine-similarity embeddings — each candidate link is written with `origin=ai` and a confidence score, **never silently merged into the item itself** — the user can accept, reject, or ignore suggested links, and every accept/reject is written to `ledger_entries`.

### 4.4 Librarian chat (RAG)

`routes_librarian.py`: takes the user's message, runs hybrid search (full-text + vector) over their `items`, assembles the top-N matches with snippets, sends them as context to Claude with a system prompt that requires the model to **cite item ids** for any claim it makes, and returns the answer plus a list of `{item_id, snippet}` the client renders as tappable hyperlinks back into the library. If the retrieved context doesn't support an answer, the librarian says so explicitly rather than guessing — no fabricated capability, matching this repo's own standard on hallucination as an architectural failure, not "model behavior."

## 5. Android client

Stack: **Kotlin**, **Jetpack Compose**, **Hilt** (DI), **Room** (local cache/offline queue), **Retrofit + OkHttp** (API client), **WorkManager** (background upload/sync), **androidx.exifinterface** (GPS/timestamp extraction), **Coil** (image loading).

Directory layout (`/android/app/src/main/java/com/archivist/app`):

```
MainActivity.kt                    Compose nav host
ui/
  library/LibraryScreen.kt          grid/list of items, tag filter chips
  search/SearchScreen.kt            search bar -> hybrid search results
  librarian/LibrarianChatScreen.kt   chat UI, tappable citations
  importer/ImportScreen.kt           entry points: pick files, import SMS/call export, connect Gmail
  theme/                              Compose theme
capture/
  ShareReceiverActivity.kt          handles ACTION_SEND / ACTION_SEND_MULTIPLE from any app (screenshots, photos, PDFs shared in)
  GpsExifExtractor.kt                 reads EXIF GPS + DateTimeOriginal from an image Uri
  SmsCallLogImporter.kt               parses SMS Backup & Restore XML and call-log CSV into upload-ready payloads
  GmailImportLauncher.kt              kicks off Google OAuth, hands token to backend import endpoint
data/
  local/                              Room entities/DAO: local cache of Item metadata + pending-upload queue
  remote/                             Retrofit ArchivistApi interface + DTOs
  repository/                         ItemRepository — single source of truth the UI reads from
sync/
  UploadWorker.kt                     WorkManager worker: drains the pending-upload queue, resumable, retries with backoff
di/                                   Hilt modules (network, database)
```

### 5.1 Capture surfaces (how content gets in)

1. **Share sheet** — Archivist registers as a share target (`ACTION_SEND`/`ACTION_SEND_MULTIPLE`) so the user can share a screenshot, photo, or document from any app straight into the archive.
2. **File/photo picker** — standard `ACTION_OPEN_DOCUMENT` / Photo Picker for bulk import.
3. **GPS/timestamp** — read from image EXIF at import time; if absent, falls back to file modified time and no location.
4. **SMS/call-log import** — user exports from their phone (e.g. SMS Backup & Restore XML, or their carrier/OS call-log export), picks the file in Archivist, which parses it client-side into structured records and uploads them as `sms_export`/`call_log_export` items. No `READ_SMS` or `READ_CALL_LOG` permission is requested by this app.
5. **Email** — Gmail OAuth (standard Google Sign-In + Gmail readonly scope), backend pulls matching messages via the Gmail API rather than the client touching raw SMS/mail permissions.
6. **Recordings** — user records via the system recorder or a simple in-app `MediaRecorder` screen; file + GPS + timestamp uploaded like any other item.

### 5.2 Sync

`UploadWorker` is a `CoroutineWorker` scheduled via WorkManager with network + battery constraints, draining a Room-backed upload queue with resumable chunked uploads and exponential backoff — so capture works offline and syncs when connectivity returns.

## 6. Security & privacy posture

- All uploads go over TLS to a backend the user controls (self-hosted), not a third-party SaaS.
- Raw files at rest are stored in object storage the user provisions (their own S3/R2/MinIO); nothing is sent to a model provider except the minimum content needed for a specific OCR/tagging/chat call, and that's documented here, not hidden.
- The `ledger_entries` table makes every AI-driven mutation (tag added, link suggested, OCR run) inspectable and attributable — mirroring this repo's own Transformation Ledger requirement.
- SMS/call-log data enters only via explicit user-initiated file import, never live device permission — this is a privacy floor, not just a Play Store workaround.

## 7. What's scaffolded vs. stubbed in this pass

Real/working shape, minimal implementation:
- Backend FastAPI app boots, DB models + migrations, docker-compose dev stack, ingest → job queue → pipeline dispatch wiring, Claude-backed OCR/vision-tagging/embedding/librarian-chat call sites.
- Android Gradle project, Compose nav skeleton, Room schema, Retrofit interface, WorkManager upload worker skeleton, EXIF GPS extractor (real logic), SMS/call-log parsers (real parsing logic for the common export formats).

Left as clearly marked TODOs for a follow-up pass:
- Gmail OAuth flow wiring (client + backend token exchange) — interface defined, not implemented.
- Google Drive mirror job — interface defined, not implemented.
- Audio transcription step — interface defined, not implemented.
- Auth UI on Android (login/register screens) — backend endpoints exist, client screens don't yet.
