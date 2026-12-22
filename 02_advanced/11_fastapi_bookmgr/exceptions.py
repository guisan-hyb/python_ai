"""
全局异常处理
- 业务异常(BusinessException)：返回业务码
- FastAPI HTTP 异常：返回对应状态码
- 参数校验异常(RequestValidationError)：提取具体字段错误
- 兜底异常：生产环境隐藏细节，统一返回 500
"""
import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from schemas import ResponseModel

logger = logging.getLogger("app.exceptions")


class BusinessException(Exception):
    """业务异常：code 为业务码，msg 为提示信息"""

    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg


def register_exception_handler(app: FastAPI):
    # ---------- 业务异常 ----------
    @app.exception_handler(BusinessException)
    async def business_exception_handler(request: Request, exc: BusinessException):
        return JSONResponse(
            status_code=200,
            content=ResponseModel.fail(code=exc.code, msg=exc.msg).model_dump(),
        )

    # ---------- FastAPI/Starlette HTTP 异常 ----------
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content=ResponseModel.fail(code=exc.status_code, msg=str(exc.detail)).model_dump(),
        )

    # ---------- Pydantic 参数校验异常 ----------
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        errors = exc.errors()
        first = errors[0] if errors else {}
        loc = ".".join(str(x) for x in first.get("loc", []))
        msg = f"参数校验失败: {loc} {first.get('msg', '')}".strip()
        logger.warning("validation error: %s %s -> %s", request.method, request.url.path, errors[:3])
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=ResponseModel.fail(code=422, msg=msg).model_dump(),
        )

    # ---------- 其他异常兜底 ----------
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.exception("unhandled error: %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=ResponseModel.fail(code=500, msg="服务器内部异常，请稍后重试").model_dump(),
        )
