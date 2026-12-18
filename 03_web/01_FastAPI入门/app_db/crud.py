"""CRUD 函数：第一个参数显式传 Session，便于测试与复用。"""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app_db.models import Item
from app_db.schemas import ItemCreate, ItemUpdate


def create_item(db: Session, data: ItemCreate) -> Item:
    item = Item(**data.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def get_item(db: Session, item_id: int) -> Item | None:
    return db.get(Item, item_id)


def list_items(db: Session, offset: int, limit: int) -> tuple[list[Item], int]:
    total = db.scalar(select(func.count()).select_from(Item)) or 0
    rows = db.scalars(
        select(Item).order_by(Item.id).offset(offset).limit(limit),
    ).all()
    return list(rows), total


def update_item(db: Session, item: Item, data: ItemUpdate) -> Item:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item


def delete_item(db: Session, item: Item) -> None:
    db.delete(item)
    db.commit()
