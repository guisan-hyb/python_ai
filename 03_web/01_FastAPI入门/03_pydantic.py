"""Pydantic 模型：字段校验、嵌套模型、响应模型、部分更新。

运行：
    uv run fastapi dev 03_web/01_FastAPI入门/03_pydantic.py

这个文件用内存字典代替数据库，方便观察校验行为。
"""

from typing import Annotated

from fastapi import FastAPI, HTTPException, Path, Response, status
from pydantic import BaseModel, ConfigDict, Field, field_validator

app = FastAPI(title="Pydantic 模型演示")


class Address(BaseModel):
    city: str = Field(min_length=1, max_length=30)
    street: str | None = None


class ItemIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=50, examples=["机械键盘"])
    price_cents: int = Field(gt=0, description="价格，单位：分")
    tags: list[str] = Field(default_factory=list, max_length=5)
    address: Address | None = None

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("name 不能全是空白字符")
        return value.strip()


class ItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=50)
    price_cents: int | None = Field(default=None, gt=0)
    tags: list[str] | None = Field(default=None, max_length=5)


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price_cents: int
    tags: list[str]


items: dict[int, ItemOut] = {}
next_id = 1


@app.post("/items", response_model=ItemOut, status_code=status.HTTP_201_CREATED)
def create_item(item: ItemIn, response: Response) -> ItemOut:
    global next_id
    stored = ItemOut(
        id=next_id,
        name=item.name,
        price_cents=item.price_cents,
        tags=item.tags,
    )
    items[next_id] = stored
    response.headers["Location"] = f"/items/{next_id}"
    next_id += 1
    return stored


@app.get("/items", response_model=list[ItemOut])
def list_items() -> list[ItemOut]:
    return list(items.values())


@app.get("/items/{item_id}", response_model=ItemOut)
def get_item(item_id: Annotated[int, Path(ge=1)]) -> ItemOut:
    if item_id not in items:
        raise HTTPException(status_code=404, detail=f"商品 {item_id} 不存在")
    return items[item_id]


@app.patch("/items/{item_id}", response_model=ItemOut)
def update_item(item_id: int, patch: ItemUpdate) -> ItemOut:
    if item_id not in items:
        raise HTTPException(status_code=404, detail=f"商品 {item_id} 不存在")
    data = patch.model_dump(exclude_unset=True)
    updated = items[item_id].model_copy(update=data)
    items[item_id] = updated
    return updated


@app.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int) -> None:
    if item_id not in items:
        raise HTTPException(status_code=404, detail=f"商品 {item_id} 不存在")
    del items[item_id]
