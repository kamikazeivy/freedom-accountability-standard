import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.db.models import Item, ItemTag, LedgerEntry, Link, Tag, User
from app.db.session import get_db
from app.schemas.item import ItemDetail, ItemSummary, LinkCreateRequest, LinkOut, TagUpdateRequest

router = APIRouter(prefix="/api/v1/items", tags=["items"])


@router.get("", response_model=list[ItemSummary])
def list_items(
    kind: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Item]:
    query = db.query(Item).filter(Item.user_id == user.id)
    if kind:
        query = query.filter(Item.kind == kind)
    return query.order_by(Item.created_at.desc()).limit(200).all()


@router.get("/{item_id}", response_model=ItemDetail)
def get_item(
    item_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Item:
    item = (
        db.query(Item)
        .options(joinedload(Item.tags).joinedload(ItemTag.tag))
        .filter(Item.id == item_id, Item.user_id == user.id)
        .first()
    )
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found")

    links = db.query(Link).filter(Link.from_item_id == item_id).all()

    result = ItemDetail.model_validate(item)
    result.tags = [
        {"id": it.tag.id, "name": it.tag.name, "origin": it.origin} for it in item.tags
    ]
    result.links = [LinkOut.model_validate(link) for link in links]
    return result


@router.patch("/{item_id}/tags", response_model=ItemDetail)
def update_tags(
    item_id: uuid.UUID,
    payload: TagUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Item:
    item = db.query(Item).filter(Item.id == item_id, Item.user_id == user.id).first()
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found")

    for name in payload.add:
        tag = db.query(Tag).filter(Tag.user_id == user.id, Tag.name == name).first()
        if tag is None:
            tag = Tag(user_id=user.id, name=name)
            db.add(tag)
            db.flush()
        exists = (
            db.query(ItemTag)
            .filter(ItemTag.item_id == item.id, ItemTag.tag_id == tag.id)
            .first()
        )
        if not exists:
            db.add(ItemTag(item_id=item.id, tag_id=tag.id, origin="user"))
            db.add(
                LedgerEntry(item_id=item.id, action="tag_added", origin="user", reason=name)
            )

    for name in payload.remove:
        tag = db.query(Tag).filter(Tag.user_id == user.id, Tag.name == name).first()
        if tag:
            db.query(ItemTag).filter(
                ItemTag.item_id == item.id, ItemTag.tag_id == tag.id
            ).delete()
            db.add(
                LedgerEntry(item_id=item.id, action="tag_removed", origin="user", reason=name)
            )

    db.commit()
    return get_item(item_id, db, user)


@router.post("/{item_id}/links", response_model=LinkOut, status_code=201)
def create_link(
    item_id: uuid.UUID,
    payload: LinkCreateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Link:
    item = db.query(Item).filter(Item.id == item_id, Item.user_id == user.id).first()
    target = db.query(Item).filter(Item.id == payload.to_item_id, Item.user_id == user.id).first()
    if item is None or target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found")

    link = Link(
        from_item_id=item.id,
        to_item_id=target.id,
        relation=payload.relation,
        origin="user",
    )
    db.add(link)
    db.add(
        LedgerEntry(
            item_id=item.id,
            action="link_created",
            origin="user",
            reason=f"linked to {target.id} ({payload.relation})",
        )
    )
    db.commit()
    db.refresh(link)
    return link
