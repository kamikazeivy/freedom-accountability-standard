import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import Item, User
from app.db.session import get_db
from app.pipeline.librarian import answer_with_citations
from app.schemas.librarian import LibrarianChatRequest, LibrarianChatResponse

router = APIRouter(prefix="/api/v1/librarian", tags=["librarian"])


@router.post("/chat", response_model=LibrarianChatResponse)
def chat(
    payload: LibrarianChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> LibrarianChatResponse:
    conversation_id = payload.conversation_id or uuid.uuid4()
    answer, citations = answer_with_citations(db, user.id, payload.message)
    return LibrarianChatResponse(
        answer=answer,
        citations=citations,
        conversation_id=conversation_id,
    )
