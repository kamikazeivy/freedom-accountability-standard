# Archivist

A self-hosted personal archive: import documents, screenshots, photos,
recordings, email (via Gmail API), GPS-tagged media, and manually-exported
SMS/call logs; get automatic OCR, AI tagging, semantic search, a
cross-item hyperlink graph, and an AI "Librarian" chat assistant over all
of it.

- **`docs/ARCHITECTURE.md`** — full design: data flow, data model, API
  surface, the pipeline, and — importantly — what's real vs. stubbed in this
  pass, plus the platform constraints (iOS has no SMS/call-log API at all;
  Android restricts it to the default SMS/Phone app) that shaped the scope.
- **`backend/`** — FastAPI + Postgres/pgvector + S3-compatible storage +
  Redis/RQ worker. Ingest → OCR/vision-tagging/embeddings/librarian-chat are
  wired to real Claude API calls.
- **`android/`** — Kotlin/Compose client. Share-sheet capture, EXIF GPS
  extraction, Room-backed offline upload queue via WorkManager, and
  file-based (not live-permission) SMS/call-log import.

Start with `docs/ARCHITECTURE.md` for the why/what before touching either
subproject.

---

This repository also contains **The Freedom & Accountability Standard**
(`freedom_accountability_standard.md` and related documents) — the
governance principles this codebase itself was built under: nothing touches
user intent without leaving a footprint, no fabricated capability, no
silent modification. The Archivist design mirrors this directly — e.g. the
backend's `ledger_entries` table is a literal implementation of the
Standard's Transformation Ledger requirement.
