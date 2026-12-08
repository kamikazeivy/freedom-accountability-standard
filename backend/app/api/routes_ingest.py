from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.storage import build_storage_key, put_object
from app.db.models import Item, Job, LedgerEntry, User
from app.db.session import get_db
from app.schemas.item import ItemDetail
from app.workers.enqueue import enqueue_extract_job

router = APIRouter(prefix="/api/v1/items", tags=["ingest"])

ALLOWED_KINDS = {"document", "screenshot", "photo", "recording", "email", "sms_export", "call_log_export"}


@router.post("", response_model=ItemDetail, status_code=201)
async def upload_item(
    file: UploadFile = File(...),
    kind: str = Form(...),
    source: str = Form("upload"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Item:
    """Accepts one raw file, stores it immutably in object storage, and enqueues
    the extraction pipeline. The item is visible to the client immediately in
    `pending` status — nothing is silently processed out of view."""

    if kind not in ALLOWED_KINDS:
        kind = "document"

    body = await file.read()
    storage_key = build_storage_key(user.id, file.filename or "upload.bin")
    put_object(storage_key, body, file.content_type)

    item = Item(
        user_id=user.id,
        kind=kind,
        storage_key=storage_key,
        original_filename=file.filename,
        mime_type=file.content_type,
        source=source,
        status="pending",
    )
    db.add(item)
    db.flush()

    db.add(
        LedgerEntry(
            item_id=item.id,
            action="item_uploaded",
            origin="user",
            reason=f"uploaded via {source}",
        )
    )

    job = Job(item_id=item.id, job_type="extract", status="pending")
    db.add(job)
    db.commit()
    db.refresh(item)

    enqueue_extract_job(str(job.id))

    return item
