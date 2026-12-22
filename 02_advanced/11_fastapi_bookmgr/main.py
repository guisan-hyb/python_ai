"""
应用入口：企业级图书管理系统 API
- 中间件链：请求ID → 安全头 → 限流 → CORS → 访问日志 → 路由
- 生命周期：启动时自动建表(开发环境) / 生产建议使用 Alembic 迁移
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from exceptions import register_exception_handler
from middleware.access_log import AccessLogMiddleware
from middleware.rate_limit import RateLimitMiddleware
from middleware.request_id import RequestIDMiddleware
from middleware.security_headers import SecurityHeadersMiddleware
from routers.auth import router as auth_router
from routers.book import router as book_router
from routers.borrows import router as borrows_router
from routers.category import router as category_router
from routers.stats import router as stats_router
from routers.users import router as users_router

# ---------- 日志 ----------
logging.basicConfig(
    level=logging.INFO if not settings.DEBUG else logging.DEBUG,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：启动初始化 / 关闭清理"""
    # ---- 启动：自动建表(仅用于开发快速起步；生产请用 Alembic) ----
    from database import Base, engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("数据库表结构就绪")

    yield

    # ---- 关闭：释放连接池 ----
    await engine.dispose()
    logger.info("数据库连接池已释放")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="企业级图书馆管理系统 REST API（FastAPI + MySQL + JWT + RBAC）",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url=f"{settings.API_PREFIX}/openapi.json",
)

# ---------- 中间件(按注册顺序执行) ----------
app.add_middleware(AccessLogMiddleware)             # 访问日志(最外层,最先记录)
app.add_middleware(RateLimitMiddleware)             # 限流
app.add_middleware(CORSMiddleware,                  # CORS
                   allow_origins=settings.ALLOW_ORIGINS,
                   allow_credentials=True,
                   allow_methods=["*"],
                   allow_headers=["*"])
app.add_middleware(SecurityHeadersMiddleware)       # 安全响应头
app.add_middleware(RequestIDMiddleware)             # 请求ID(最内层,最先注入 request.state)

# ---------- 全局异常注册 ----------
register_exception_handler(app)

# ---------- 路由挂载 ----------
app.include_router(auth_router, prefix=settings.API_PREFIX)
app.include_router(book_router, prefix=settings.API_PREFIX)
app.include_router(category_router, prefix=settings.API_PREFIX)
app.include_router(borrows_router, prefix=settings.API_PREFIX)
app.include_router(users_router, prefix=settings.API_PREFIX)
app.include_router(stats_router, prefix=settings.API_PREFIX)


@app.get("/health", tags=["系统"], summary="健康检查")
async def health_check():
    return {"status": "ok", "app": settings.APP_NAME, "version": settings.APP_VERSION}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=settings.DEBUG)
