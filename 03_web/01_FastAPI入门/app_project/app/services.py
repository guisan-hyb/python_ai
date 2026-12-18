"""业务逻辑层：不依赖 FastAPI，只依赖 Session 和领域对象。"""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.db.models import Item, User
from app.schemas import ItemCreate, ItemUpdate


class UsernameAlreadyExists(Exception):
    def __init__(self, username: str) -> None:
        self.username = username


class ItemNotFound(Exception):
    def __init__(self, item_id: int) -> None:
        self.item_id = item_id


class NotItemOwner(Exception):
    def __init__(self, item_id: int, user_id: int) -> None:
        self.item_id = item_id
        self.user_id = user_id


def create_user(db: Session, username: str, password: str) -> User:
    if db.scalar(select(User).where(User.username == username)) is not None:
        raise UsernameAlreadyExists(username)
    user = User(username=username, hashed_password=hash_password(password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_user_by_username(db: Session, username: str) -> User | None:
    return db.scalar(select(User).where(User.username == username))


def authenticate_user(db: Session, username: str, password: str) -> User | None:
    user = get_user_by_username(db, username)
    if user is None or not verify_password(password, user.hashed_password):
        return None
    return user


def create_item(db: Session, data: ItemCreate, owner_id: int) -> Item:
    item = Item(**data.model_dump(), owner_id=owner_id)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def list_items(db: Session, offset: int, limit: int) -> tuple[list[Item], int]:
    total = db.scalar(select(func.count()).select_from(Item)) or 0
    rows = db.scalars(
        select(Item).order_by(Item.id).offset(offset).limit(limit),
    ).all()
    return list(rows), total


def get_item(db: Session, item_id: int) -> Item:
    item = db.get(Item, item_id)
    if item is None:
        raise ItemNotFound(item_id)
    return item


def update_item(db: Session, item_id: int, data: ItemUpdate, user: User) -> Item:
    item = get_item(db, item_id)
    if item.owner_id != user.id:
        raise NotItemOwner(item_id, user.id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item


def delete_item(db: Session, item_id: int, user: User) -> None:
    item = get_item(db, item_id)
    if item.owner_id != user.id:
        raise NotItemOwner(item_id, user.id)
    db.delete(item)
    db.commit()
