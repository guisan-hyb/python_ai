"""商品接口：读公开，写需要登录，改删校验归属。"""

from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser, DbSession
from app.schemas import ItemCreate, ItemOut, ItemPage, ItemUpdate
from app.services import create_item, delete_item, get_item, list_items, update_item

router = APIRouter(prefix="/items", tags=["items"])


@router.post("", response_model=ItemOut, status_code=status.HTTP_201_CREATED)
def create(payload: ItemCreate, db: DbSession, user: CurrentUser):
    return create_item(db, payload, owner_id=user.id)


@router.get("", response_model=ItemPage)
def list_all(
    db: DbSession,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    rows, total = list_items(db, offset, limit)
    return ItemPage(total=total, items=rows)


@router.get("/{item_id}", response_model=ItemOut)
def detail(item_id: int, db: DbSession):
    return get_item(db, item_id)


@router.patch("/{item_id}", response_model=ItemOut)
def patch(item_id: int, payload: ItemUpdate, db: DbSession, user: CurrentUser):
    return update_item(db, item_id, payload, user)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove(item_id: int, db: DbSession, user: CurrentUser) -> None:
    delete_item(db, item_id, user)
