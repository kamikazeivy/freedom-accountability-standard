import uuid

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import Item, ItemEmbedding
from app.pipeline.anthropic_client import get_client
from app.pipeline.embeddings import embed_text
from app.schemas.librarian import Citation

SYSTEM_PROMPT = (
    "You are the Archivist Librarian, a retrieval-grounded assistant answering "
    "questions about the user's own personal archive (documents, screenshots, "
    "photos, emails, imported SMS/call-log exports). You are given a set of "
    "retrieved snippets, each tagged with an item id. Rules:\n"
    "1. Only answer using the provided snippets. If they don't contain the "
    "answer, say so plainly instead of guessing.\n"
    "2. Every factual claim must reference the item id(s) it came from.\n"
    "3. Never fabricate a date, name, or detail not present in the snippets."
)


def _retrieve(db: Session, user_id: uuid.UUID, message: str, limit: int = 8) -> list[Item]:
    query_embedding = embed_text(message)
    results = (
        db.query(Item)
        .join(ItemEmbedding, ItemEmbedding.item_id == Item.id)
        .filter(Item.user_id == user_id)
        .order_by(ItemEmbedding.embedding.cosine_distance(query_embedding))
        .limit(limit)
        .all()
    )
    return results


def answer_with_citations(db: Session, user_id: uuid.UUID, message: str) -> tuple[str, list[Citation]]:
    settings = get_settings()
    items = _retrieve(db, user_id, message)

    if not items:
        return (
            "I don't have anything indexed yet that relates to that — nothing "
            "was found in your archive to answer from.",
            [],
        )

    context_blocks = []
    for item in items:
        snippet = (item.ocr_text or item.vision_caption or item.original_filename or "")[:800]
        context_blocks.append(f"[item_id={item.id}]\n{snippet}")

    context_text = "\n\n---\n\n".join(context_blocks)

    client = get_client()
    response = client.messages.create(
        model=settings.librarian_model,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Retrieved context:\n\n{context_text}\n\nQuestion: {message}",
            }
        ],
    )

    answer = "".join(block.text for block in response.content if block.type == "text").strip()
    citations = [
        Citation(item_id=item.id, snippet=(item.ocr_text or item.vision_caption or "")[:200])
        for item in items
        if str(item.id) in answer
    ]
    if not citations:
        # Model didn't literally echo ids into prose — still surface what was
        # retrieved so the client can show "based on these items" rather than
        # nothing.
        citations = [
            Citation(item_id=item.id, snippet=(item.ocr_text or item.vision_caption or "")[:200])
            for item in items[:3]
        ]

    return answer, citations
