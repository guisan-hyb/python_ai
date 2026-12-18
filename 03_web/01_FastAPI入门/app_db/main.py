"""数据库示例入口：分页列表、创建、查询、部分更新、删除。

运行：
    uv run fastapi dev 03_web/01_FastAPI入门/app_db/main.py
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy.orm import Session

from app_db import crud
from app_db.database import engine, get_db
from app_db.models import Base
from app_db.schemas import ItemCreate, ItemOut, ItemPage, ItemUpdate


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="SQLAlchemy 示例", lifespan=lifespan)

DbSession = Annotated[Session, Depends(get_db)]


@app.post("/items", response_model=ItemOut, status_code=status.HTTP_201_CREATED)
def create_item(payload: ItemCreate, db: DbSession):
    return crud.create_item(db, payload)


@app.get("/items", response_model=ItemPage)
def list_items(
    db: DbSession,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    rows, total = crud.list_items(db, offset, limit)
    return ItemPage(total=total, items=rows)


@app.get("/items/{item_id}", response_model=ItemOut)
def get_item(item_id: int, db: DbSession):
    item = crud.get_item(db, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"商品 {item_id} 不存在")
    return item


@app.patch("/items/{item_id}", response_model=ItemOut)
def update_item(item_id: int, payload: ItemUpdate, db: DbSession):
    item = crud.get_item(db, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"商品 {item_id} 不存在")
    return crud.update_item(db, item, payload)


@app.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int, db: DbSession) -> None:
    item = crud.get_item(db, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"商品 {item_id} 不存在")
    crud.delete_item(db, item)
