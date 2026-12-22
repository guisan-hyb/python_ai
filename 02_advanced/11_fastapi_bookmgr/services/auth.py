"""
认证服务：注册 / 登录 / 刷新令牌 / 修改密码
"""
from datetime import datetime, timedelta, UTC

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from exceptions import BusinessException
from models import UserDB, UserRole, UserStatus
from schemas import RegisterIn, TokenResp, ChangePasswordIn
from security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)


class AuthService:
    @staticmethod
    async def register(db: AsyncSession, data: RegisterIn) -> UserDB:
        """注册读者账号；用户名/邮箱唯一性校验"""
        dup = await db.execute(
            select(UserDB).where(
                (UserDB.username == data.username) | (UserDB.email == data.email)
            )
        )
        if dup.scalar_one_or_none():
            raise BusinessException(code=400, msg="用户名或邮箱已被注册")

        user = UserDB(
            username=data.username,
            password_hash=hash_password(data.password),
            real_name=data.real_name,
            email=data.email,
            phone=data.phone,
            role=UserRole.READER,
            status=UserStatus.ACTIVE,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user

    @staticmethod
    async def login(db: AsyncSession, username: str, password: str) -> TokenResp:
        """登录：校验账号、密码、状态；签发 access + refresh 令牌"""
        result = await db.execute(select(UserDB).where(UserDB.username == username))
        user = result.scalar_one_or_none()
        if user is None or not verify_password(password, user.password_hash):
            raise BusinessException(code=400, msg="用户名或密码错误")

        if user.status != UserStatus.ACTIVE:
            raise BusinessException(code=403, msg="账号已被禁用，请联系管理员")

        user.last_login_at = datetime.now(UTC)
        await db.commit()

        return TokenResp(
            access_token=create_access_token(user.id, user.role),
            refresh_token=create_refresh_token(user.id),
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    @staticmethod
    async def refresh(db: AsyncSession, refresh_token: str) -> TokenResp:
        """刷新令牌：校验 refresh 类型令牌，签发新 access 令牌"""
        try:
            payload = decode_token(refresh_token)
            if payload.get("type") != "refresh" or payload.get("sub") is None:
                raise BusinessException(code=401, msg="刷新令牌无效")
            user_id = int(payload["sub"])
        except Exception:
            raise BusinessException(code=401, msg="刷新令牌无效或已过期")

        result = await db.execute(select(UserDB).where(UserDB.id == user_id))
        user = result.scalar_one_or_none()
        if user is None or user.status != UserStatus.ACTIVE:
            raise BusinessException(code=403, msg="账号不可用")

        return TokenResp(
            access_token=create_access_token(user.id, user.role),
            refresh_token=create_refresh_token(user.id),
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    @staticmethod
    async def change_password(
        db: AsyncSession, user: UserDB, data: ChangePasswordIn
    ) -> None:
        """修改密码：必须校验旧密码，新密码不得与旧密码相同"""
        if not verify_password(data.old_password, user.password_hash):
            raise BusinessException(code=400, msg="原密码不正确")
        if data.old_password == data.new_password:
            raise BusinessException(code=400, msg="新密码不能与原密码相同")
        user.password_hash = hash_password(data.new_password)
        await db.commit()
