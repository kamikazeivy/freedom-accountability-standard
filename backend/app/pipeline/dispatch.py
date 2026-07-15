"""Routes a pending Item through the right extraction steps for its kind,
then embeds + links it. Every step that mutates the item appends a
LedgerEntry — this function is the one place "processing" happens, so it's
also the one place to look to see everything the pipeline does to an item.
"""

from sqlalchemy.orm import Session

from app.core.storage import get_object_bytes
from app.db.models import Item, ItemEmbedding, LedgerEntry
from app.pipeline.embeddings import embed_text
from app.pipeline.exif_gps import extract_exif
from app.pipeline.linker import suggest_links_for_item
from app.pipeline.ocr import ocr_image
from app.pipeline.vision_tagging import tag_image

IMAGE_KINDS = {"screenshot", "photo"}
IMAGE_MIME_PREFIXES = ("image/",)


def process_item(db: Session, item: Item) -> None:
    item.status = "processing"
    db.commit()

    try:
        if item.kind in IMAGE_KINDS or (item.mime_type or "").startswith(IMAGE_MIME_PREFIXES):
            _process_image(db, item)
        elif item.kind == "document":
            _process_document(db, item)
        # email / sms_export / call_log_export already carry their searchable
        # text at creation time (see routes_import.py) — nothing to extract.

        text_for_embedding = " ".join(
            filter(None, [item.ocr_text, item.vision_caption, item.original_filename])
        )
        vector = embed_text(text_for_embedding)
        embedding = ItemEmbedding(item_id=item.id, embedding=vector, model_version="voyage-3")
        db.merge(embedding)

        db.add(LedgerEntry(item_id=item.id, action="processed", origin="system", reason=item.kind))
        item.status = "ready"
        db.commit()
        db.refresh(item)

        suggest_links_for_item(db, item)
        db.commit()

    except Exception as exc:  # noqa: BLE001 — pipeline failures must surface, not vanish
        item.status = "failed"
        db.add(
            LedgerEntry(
                item_id=item.id,
                action="processing_failed",
                origin="system",
                reason=str(exc),
            )
        )
        db.commit()
        raise


def _process_image(db: Session, item: Item) -> None:
    raw = get_object_bytes(item.storage_key)
    media_type = item.mime_type or "image/jpeg"

    exif = extract_exif(raw)
    if exif.lat is not None:
        item.gps_lat = exif.lat
        item.gps_lon = exif.lon
    if exif.captured_at is not None and item.captured_at is None:
        item.captured_at = exif.captured_at

    item.ocr_text = ocr_image(raw, media_type)

    tagging = tag_image(raw, media_type)
    item.vision_caption = tagging.caption
    item.extra = {**(item.extra or {}), "ai_suggested_tags": tagging.tags}


def _process_document(db: Session, item: Item) -> None:
    raw = get_object_bytes(item.storage_key)
    media_type = item.mime_type or "application/octet-stream"

    if media_type.startswith("image/"):
        _process_image(db, item)
        return

    # Non-image documents (PDF/DOCX/etc.): a real implementation extracts
    # native text (e.g. pypdf) and only falls back to page-image OCR for
    # scanned pages. Left as a follow-up — this pass wires the call site so
    # swapping in a real extractor is a one-function change.
    item.ocr_text = None
