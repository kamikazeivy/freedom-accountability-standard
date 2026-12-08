import uuid

from pydantic import BaseModel


class LibrarianChatRequest(BaseModel):
    message: str
    conversation_id: uuid.UUID | None = None


class Citation(BaseModel):
    item_id: uuid.UUID
    snippet: str


class LibrarianChatResponse(BaseModel):
    answer: str
    citations: list[Citation]
    conversation_id: uuid.UUID
