"""路径参数、查询参数、枚举参数与通配路径。

运行：
    uv run fastapi dev 03_web/01_FastAPI入门/02_params.py

可以打开 /docs 直接在页面里点 "Try it out" 试参数。
"""

from enum import StrEnum
from typing import Annotated

from fastapi import FastAPI, Path, Query

app = FastAPI(title="参数演示")


class ItemType(StrEnum):
    book = "book"
    electronics = "electronics"
    food = "food"


@app.get("/items/{item_id}")
def get_item(
    item_id: Annotated[int, Path(ge=1, description="商品 ID，必须大于等于 1")],
    q: Annotated[str | None, Query(max_length=20, description="搜索关键词")] = None,
) -> dict[str, object]:
    return {"item_id": item_id, "q": q}


@app.get("/items/")
def list_items(
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
    item_type: ItemType | None = None,
    tags: Annotated[list[str] | None, Query(description="可重复传，如 ?tags=a&tags=b")] = None,
) -> dict[str, object]:
    return {
        "skip": skip,
        "limit": limit,
        "item_type": item_type,
        "tags": tags or [],
    }


@app.get("/users/{user_id}/orders/{order_id}")
def get_user_order(user_id: int, order_id: int) -> dict[str, int]:
    return {"user_id": user_id, "order_id": order_id}


@app.get("/files/{file_path:path}")
def read_file(file_path: str) -> dict[str, str]:
    return {"file_path": file_path}
