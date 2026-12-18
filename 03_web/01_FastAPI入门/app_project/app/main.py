"""应用入口：装配路由、生命周期、CORS 与异常映射。

运行：
    uv run fastapi dev 03_web/01_FastAPI入门/app_project/app/main.py

启动后会自动创建表并写入演示账号 demo / demo123456。
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import auth, items
from app.core.config import get_settings
from app.db.models import Base
from app.db.session import SessionLocal, engine
from app.services import (
    ItemNotFound,
    NotItemOwner,
    UsernameAlreadyExists,
    create_user,
)

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        try:
            create_user(db, "demo", "demo123456")
        except UsernameAlreadyExists:
            logger.info("演示用户已存在")
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ItemNotFound)
async def handle_item_not_found(request: Request, exc: ItemNotFound) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={"error": "item_not_found", "item_id": exc.item_id},
    )


@app.exception_handler(NotItemOwner)
async def handle_not_owner(request: Request, exc: NotItemOwner) -> JSONResponse:
    return JSONResponse(
        status_code=403,
        content={"error": "forbidden", "item_id": exc.item_id, "user_id": exc.user_id},
    )


@app.exception_handler(UsernameAlreadyExists)
async def handle_duplicate_user(request: Request, exc: UsernameAlreadyExists) -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content={"error": "username_exists", "username": exc.username},
    )


app.include_router(auth.router)
app.include_router(items.router)


@app.get("/", tags=["health"])
def root() -> dict[str, str]:
    return {"message": "FastAPI 分层示例", "docs": "/docs"}


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}
