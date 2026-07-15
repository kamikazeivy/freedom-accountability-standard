# Archivist backend

FastAPI + Postgres/pgvector + S3-compatible storage + Redis/RQ worker. See
`docs/ARCHITECTURE.md` at the repo root for the full design.

## Local dev

```bash
cp .env.example .env
# fill in ANTHROPIC_API_KEY at minimum; MinIO/Postgres/Redis defaults work as-is

docker compose up -d postgres redis minio
pip install -r requirements.txt
alembic upgrade head

# terminal 1
uvicorn app.main:app --reload

# terminal 2
python -m app.workers.worker
```

Or run the whole stack in containers: `docker compose up --build`.

API docs once running: http://localhost:8000/docs

## What's real vs. stubbed

See `docs/ARCHITECTURE.md` section 7. In short: ingest → queue → OCR/vision
tagging/embeddings/librarian chat are wired to real Claude API calls; Gmail
import and Google Drive mirror are stubbed (`NotImplementedError` /
`501`) with the interface already in place.

## Embeddings provider

`app/pipeline/embeddings.py` uses Voyage AI, since the Claude Messages API
doesn't expose an embeddings endpoint itself. Set `VOYAGE_API_KEY` in your
environment (the `voyageai` client reads it directly) or swap the module for
a different embedding provider — nothing else in the codebase depends on
which one you pick, as long as it keeps returning `Vector(1024)`-shaped
output (or the column dimension in the initial migration is changed to
match).
