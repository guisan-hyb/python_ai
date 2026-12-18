"""数据库示例的请求/响应模型。"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=50)
    price_cents: int = Field(gt=0)
    in_stock: bool = True


class ItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=50)
    price_cents: int | None = Field(default=None, gt=0)
    in_stock: bool | None = None


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price_cents: int
    in_stock: bool
    created_at: datetime


class ItemPage(BaseModel):
    total: int
    items: list[ItemOut]
