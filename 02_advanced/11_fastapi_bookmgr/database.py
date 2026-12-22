"""
数据库引擎与会话管理
- 异步引擎 + 连接池参数，企业级配置
- get_db 依赖：请求级会话
"""
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from config import settings

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True,            # 取连接前探活，避免使用已断开的连接
    pool_recycle=3600,             # 连接最长复用 1 小时
    pool_size=10,                  # 连接池大小
    max_overflow=20,               # 峰值可超出的连接数
    pool_timeout=30,               # 获取连接超时(秒)
)


class Base(DeclarativeBase):
    pass


AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncSession:
    """FastAPI 依赖：提供请求级数据库会话"""
    async with AsyncSessionLocal() as session:
        yield session
