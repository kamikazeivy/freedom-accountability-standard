from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.storage import build_storage_key, put_object
from app.db.models import Item, LedgerEntry, User
from app.db.session import get_db
from app.pipeline.sms_call_import import parse_call_log_csv, parse_sms_backup_xml
from app.schemas.item import ItemSummary

router = APIRouter(prefix="/api/v1/import", tags=["import"])


@router.post("/sms", response_model=list[ItemSummary], status_code=201)
async def import_sms(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Item]:
    """Import an SMS Backup & Restore-style XML export. No READ_SMS permission
    is ever requested by the client — this is a user-initiated file import,
    parsed here into one Item per conversation thread."""

    body = await file.read()
    try:
        threads = parse_sms_backup_xml(body)
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    items: list[Item] = []
    for thread in threads:
        storage_key = build_storage_key(user.id, f"sms-thread-{thread.address}.json")
        put_object(storage_key, thread.to_json_bytes(), "application/json")

        item = Item(
            user_id=user.id,
            kind="sms_export",
            storage_key=storage_key,
            original_filename=file.filename,
            mime_type="application/json",
            source="manual_import",
            status="pending",
            ocr_text=thread.as_searchable_text(),
            captured_at=thread.last_message_at,
            extra={"address": thread.address, "message_count": len(thread.messages)},
        )
        db.add(item)
        db.flush()
        db.add(
            LedgerEntry(
                item_id=item.id,
                action="item_imported",
                origin="user",
                reason="sms_backup_xml_import",
            )
        )
        items.append(item)

    db.commit()
    for item in items:
        db.refresh(item)
    return items


@router.post("/call_log", response_model=list[ItemSummary], status_code=201)
async def import_call_log(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Item]:
    """Import a call-log CSV export. No READ_CALL_LOG permission is ever
    requested by the client — user-initiated file import only."""

    body = await file.read()
    try:
        calls = parse_call_log_csv(body)
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    items: list[Item] = []
    for call in calls:
        storage_key = build_storage_key(user.id, f"call-{call.number}-{call.timestamp.isoformat()}.json")
        put_object(storage_key, call.to_json_bytes(), "application/json")

        item = Item(
            user_id=user.id,
            kind="call_log_export",
            storage_key=storage_key,
            original_filename=file.filename,
            mime_type="application/json",
            source="manual_import",
            status="ready",
            ocr_text=call.as_searchable_text(),
            captured_at=call.timestamp,
            extra={"number": call.number, "direction": call.direction, "duration_seconds": call.duration_seconds},
        )
        db.add(item)
        db.flush()
        db.add(
            LedgerEntry(
                item_id=item.id,
                action="item_imported",
                origin="user",
                reason="call_log_csv_import",
            )
        )
        items.append(item)

    db.commit()
    for item in items:
        db.refresh(item)
    return items
