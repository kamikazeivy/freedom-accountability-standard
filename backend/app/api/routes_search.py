from fastapi import APIRouter, Depends
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import Item, ItemEmbedding, User
from app.db.session import get_db
from app.pipeline.embeddings import embed_text
from app.schemas.item import ItemSummary

router = APIRouter(prefix="/api/v1/search", tags=["search"])


@router.get("", response_model=list[ItemSummary])
def search(
    q: str | None = None,
    kind: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Item]:
    """Hybrid search: full-text match on OCR/vision text, plus nearest-neighbor
    on embeddings when a query is given. Falls back to a plain browse when `q`
    is empty so this endpoint also powers the library grid's filter bar."""

    query = db.query(Item).filter(Item.user_id == user.id)
    if kind:
        query = query.filter(Item.kind == kind)

    if not q:
        return query.order_by(Item.created_at.desc()).limit(100).all()

    text_matches = query.filter(
        or_(
            Item.ocr_text.ilike(f"%{q}%"),
            Item.vision_caption.ilike(f"%{q}%"),
            Item.original_filename.ilike(f"%{q}%"),
        )
    ).limit(50).all()

    query_embedding = embed_text(q)
    semantic_matches = (
        db.query(Item)
        .join(ItemEmbedding, ItemEmbedding.item_id == Item.id)
        .filter(Item.user_id == user.id)
        .order_by(ItemEmbedding.embedding.cosine_distance(query_embedding))
        .limit(50)
        .all()
    )

    seen: set = set()
    merged: list[Item] = []
    for item in [*text_matches, *semantic_matches]:
        if item.id not in seen:
            seen.add(item.id)
            merged.append(item)
    return merged
