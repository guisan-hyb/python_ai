"""
基于内存滑动窗口的限流中间件
- 按 (client_ip, 路径前缀) 维度计数，超过阈值返回 429
- 登录/注册接口使用更严格的额度，防暴力破解
- 说明：单机内存方案，多实例部署请替换为 Redis(如 limits 库)
"""
import asyncio
import time
from collections import defaultdict, deque
from typing import Deque

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from config import settings

SENSITIVE_PREFIXES = ("/api/auth/login", "/api/auth/register")


class InMemoryRateLimiter:
    """滑动窗口计数器：{key: deque[timestamp]}"""

    def __init__(self):
        self._buckets: dict[str, Deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def hit(self, key: str, window: int, limit: int) -> bool:
        """记录一次请求；返回是否允许通过"""
        now = time.monotonic()
        async with self._lock:
            bucket = self._buckets[key]
            while bucket and now - bucket[0] > window:
                bucket.popleft()
            if len(bucket) >= limit:
                return False
            bucket.append(now)
            return True


limiter = InMemoryRateLimiter()


def _client_ip(request: Request) -> str:
    """取真实客户端 IP(支持反向代理 X-Forwarded-For 首段)"""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.url.path.startswith("/api"):
            ip = _client_ip(request)
            path = request.url.path
            is_sensitive = any(path.startswith(p) for p in SENSITIVE_PREFIXES)
            limit = settings.LOGIN_RATE_LIMIT_PER_MINUTE if is_sensitive else settings.RATE_LIMIT_PER_MINUTE
            ok = await limiter.hit(key=f"{ip}:{path}", window=60, limit=limit)
            if not ok:
                return JSONResponse(
                    status_code=429,
                    content={"code": 429, "msg": "请求过于频繁，请稍后再试", "data": None},
                    headers={"Retry-After": "60"},
                )
        return await call_next(request)
