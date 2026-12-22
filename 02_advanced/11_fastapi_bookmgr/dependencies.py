"""
FastAPI 依赖注入
- get_current_user：Bearer JWT 鉴权，返回数据库中的完整用户
- require_roles：角色权限控制(RBAC)依赖工厂
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from config import settings
from database import get_db
from models import UserDB, UserStatus
from security import decode_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_PREFIX}/auth/login")

_credentials_exc = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="登录已过期，请重新登录",
    headers={"WWW-Authenticate": "Bearer"},
)


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> UserDB:
    """解析 token → 加载用户 → 校验状态，返回完整用户对象"""
    try:
        payload = decode_token(token)
        if payload.get("type") != "access" or payload.get("sub") is None:
            raise _credentials_exc
        user_id = int(payload["sub"])
    except (JWTError, ValueError, TypeError):
        raise _credentials_exc

    result = await db.execute(select(UserDB).where(UserDB.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise _credentials_exc
    if user.status != UserStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="账号已被禁用，请联系管理员"
        )
    return user


def require_roles(*roles: str):
    """
    角色权限依赖工厂，用法：
        user: UserDB = Depends(require_roles("admin"))
        user: UserDB = Depends(require_roles("admin", "librarian"))
    """

    async def _checker(user: UserDB = Depends(get_current_user)) -> UserDB:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="无权限执行该操作"
            )
        return user

    return _checker
