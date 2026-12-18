"""错误处理：HTTPException、自定义异常、校验错误统一格式。

运行：
    uv run fastapi dev 03_web/01_FastAPI入门/05_errors.py

访问 /items/999 看自定义 404；访问 /items/0 看 422 的定制结构。
"""

from typing import Annotated

from fastapi import FastAPI, Path, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

app = FastAPI(title="错误处理演示")


class ItemNotFound(Exception):
    def __init__(self, item_id: int) -> None:
        self.item_id = item_id


@app.exception_handler(ItemNotFound)
async def item_not_found_handler(request: Request, exc: ItemNotFound) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={"error": "item_not_found", "item_id": exc.item_id},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    detail = [
        {"field": ".".join(str(part) for part in error["loc"]), "message": error["msg"]}
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={"error": "invalid_request", "detail": detail},
    )


@app.get("/items/{item_id}")
def get_item(item_id: Annotated[int, Path(ge=1)]) -> dict[str, int]:
    if item_id >= 100:
        raise ItemNotFound(item_id)
    return {"item_id": item_id}


@app.get("/boom")
def boom() -> None:
    raise RuntimeError("故意抛出的异常")
