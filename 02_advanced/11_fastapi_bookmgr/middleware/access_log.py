"""
访问日志中间件
统一记录 方法/路径/状态码/耗时/请求ID/IP，便于监控与排障。
"""
import logging
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

logger = logging.getLogger("app.access")


class AccessLogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000
        request_id = getattr(request.state, "request_id", "-")
        ip = request.client.host if request.client else "-"
        logger.info(
            "rid=%s ip=%s %s %s -> %s (%.1fms)",
            request_id, ip, request.method, request.url.path, response.status_code, duration_ms,
        )
        return response
