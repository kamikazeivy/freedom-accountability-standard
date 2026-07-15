import uuid
from datetime import datetime

from pydantic import BaseModel


class TagOut(BaseModel):
    id: uuid.UUID
    name: str
    origin: str

    class Config:
        from_attributes = True


class LinkOut(BaseModel):
    id: uuid.UUID
    to_item_id: uuid.UUID
    relation: str
    confidence: float | None
    origin: str

    class Config:
        from_attributes = True


class ItemSummary(BaseModel):
    id: uuid.UUID
    kind: str
    original_filename: str | None
    status: str
    captured_at: datetime | None
    created_at: datetime

    class Config:
        from_attributes = True


class ItemDetail(ItemSummary):
    mime_type: str | None
    gps_lat: float | None
    gps_lon: float | None
    ocr_text: str | None
    vision_caption: str | None
    tags: list[TagOut] = []
    links: list[LinkOut] = []

    class Config:
        from_attributes = True


class TagUpdateRequest(BaseModel):
    add: list[str] = []
    remove: list[str] = []


class LinkCreateRequest(BaseModel):
    to_item_id: uuid.UUID
    relation: str = "manual"
