from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_user
from app.db.models import User

router = APIRouter(prefix="/api/v1/drive", tags=["drive"])


@router.post("/mirror", status_code=status.HTTP_202_ACCEPTED)
def trigger_mirror(user: User = Depends(get_current_user)) -> dict:
    """Kicks off a backup mirror of the user's items into their Google Drive.

    NOT IMPLEMENTED in this pass — see docs/ARCHITECTURE.md section 7. The
    endpoint exists so the client and API contract are stable; wire this up
    to the Drive API (folder-per-date-or-kind, resumable upload) in a
    follow-up pass rather than faking success here.
    """
    raise HTTPException(
        status.HTTP_501_NOT_IMPLEMENTED,
        "Drive mirror is scaffolded but not implemented yet.",
    )
