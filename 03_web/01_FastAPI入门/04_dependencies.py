"""依赖注入：函数依赖、类依赖、子依赖、yield 清理、路由级依赖。

运行：
    uv run fastapi dev 03_web/01_FastAPI入门/04_dependencies.py

带 X-Token: secret 才能访问 /me、/admin/stats。
"""

from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, status

app = FastAPI(title="依赖注入演示")


def get_token(x_token: Annotated[str | None, Header()] = None) -> str:
    if x_token != "secret":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="缺少或错误的 X-Token",
        )
    return x_token


def get_current_user(token: Annotated[str, Depends(get_token)]) -> dict[str, str]:
    return {"name": "huoyibo", "token": token}


class DbSession:
    def __init__(self) -> None:
        self.closed = False

    def close(self) -> None:
        self.closed = True


def get_db():
    db = DbSession()
    try:
        yield db
    finally:
        db.close()


class Pagination:
    def __init__(self, skip: int = 0, limit: int = 10):
        self.skip = skip
        self.limit = limit


@app.get("/public")
def public() -> dict[str, str]:
    return {"message": "无需登录"}


@app.get("/me")
def me(user: Annotated[dict[str, str], Depends(get_current_user)]) -> dict[str, str]:
    return user


@app.get("/shared")
def shared(
    first: Annotated[DbSession, Depends(get_db)],
    second: Annotated[DbSession, Depends(get_db)],
) -> dict[str, bool]:
    return {"same_instance": first is second}


@app.get("/users")
def list_users(page: Annotated[Pagination, Depends()]) -> dict[str, int]:
    return {"skip": page.skip, "limit": page.limit}


admin_router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(get_token)])


@admin_router.get("/stats")
def stats() -> dict[str, int]:
    return {"users": 1, "items": 3}


app.include_router(admin_router)
