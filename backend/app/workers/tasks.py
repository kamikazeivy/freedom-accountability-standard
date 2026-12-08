import uuid

from app.db.models import Item, Job
from app.db.session import SessionLocal
from app.pipeline.dispatch import process_item


def run_extract_job(job_id: str) -> None:
    db = SessionLocal()
    try:
        job = db.get(Job, uuid.UUID(job_id))
        if job is None:
            return

        job.status = "processing"
        job.attempts += 1
        db.commit()

        item = db.get(Item, job.item_id)
        if item is None:
            job.status = "failed"
            job.error = "Item not found"
            db.commit()
            return

        try:
            process_item(db, item)
            job.status = "done"
        except Exception as exc:  # noqa: BLE001
            job.status = "failed"
            job.error = str(exc)
        db.commit()
    finally:
        db.close()
