"""Cross-item linking. Every suggestion here is written with origin="ai" and a
confidence score — never merged directly into an item's own fields — so the
user can accept/reject each one explicitly (see LedgerEntry on accept/reject
in routes_items.py). This keeps auto-linking inspectable rather than a black
box that silently reorganizes the archive.
"""

import math
from datetime import timedelta

from sqlalchemy.orm import Session

from app.db.models import Item, ItemEmbedding, Link

GPS_RADIUS_METERS = 250
TIME_WINDOW = timedelta(hours=6)
EMBEDDING_SIMILARITY_THRESHOLD = 0.85


def _haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def suggest_links_for_item(db: Session, item: Item) -> list[Link]:
    suggestions: list[Link] = []

    if item.gps_lat is not None and item.gps_lon is not None and item.captured_at is not None:
        window_start = item.captured_at - TIME_WINDOW
        window_end = item.captured_at + TIME_WINDOW
        candidates = (
            db.query(Item)
            .filter(
                Item.user_id == item.user_id,
                Item.id != item.id,
                Item.gps_lat.isnot(None),
                Item.captured_at >= window_start,
                Item.captured_at <= window_end,
            )
            .all()
        )
        for candidate in candidates:
            distance = _haversine_meters(item.gps_lat, item.gps_lon, candidate.gps_lat, candidate.gps_lon)
            if distance <= GPS_RADIUS_METERS:
                confidence = max(0.0, 1.0 - (distance / GPS_RADIUS_METERS))
                suggestions.append(
                    Link(
                        from_item_id=item.id,
                        to_item_id=candidate.id,
                        relation="location_match",
                        confidence=round(confidence, 2),
                        origin="ai",
                    )
                )

    if item.embedding is not None:
        nearest = (
            db.query(Item, ItemEmbedding)
            .join(ItemEmbedding, ItemEmbedding.item_id == Item.id)
            .filter(Item.user_id == item.user_id, Item.id != item.id)
            .order_by(ItemEmbedding.embedding.cosine_distance(item.embedding.embedding))
            .limit(5)
            .all()
        )
        for candidate, candidate_embedding in nearest:
            distance = candidate_embedding.embedding.cosine_distance(item.embedding.embedding)
            similarity = 1 - distance if isinstance(distance, float) else None
            if similarity is not None and similarity >= EMBEDDING_SIMILARITY_THRESHOLD:
                suggestions.append(
                    Link(
                        from_item_id=item.id,
                        to_item_id=candidate.id,
                        relation="same_entity",
                        confidence=round(similarity, 2),
                        origin="ai",
                    )
                )

    for link in suggestions:
        db.add(link)
    return suggestions
