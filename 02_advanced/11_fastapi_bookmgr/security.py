"""
安全模块：密码哈希 + JWT 令牌签发/解析
- 密码使用 bcrypt 加盐哈希(原生 bcrypt 库，兼容 bcrypt>=4.1，密码按 72 字节截断规范处理)
- JWT 携带标准声明：sub(user_id) / role / iat / exp / jti
"""
import uuid
from datetime import datetime, timedelta, UTC

import bcrypt
from jose import jwt, JWTError

from config import settings

# bcrypt 算法最大支持 72 字节
_BCRYPT_MAX_BYTES = 72


# =========================================================
# 密码哈希
# =========================================================
def _encode_secret(password: str) -> bytes:
    """UTF-8 编码并按 bcrypt 规范截断至 72 字节"""
    return password.encode("utf-8")[:_BCRYPT_MAX_BYTES]


def hash_password(password: str) -> str:
    """生成 bcrypt 哈希(自动加盐，默认 12 轮)"""
    return bcrypt.hashpw(_encode_secret(password), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """校验密码；哈希异常时安全返回 False"""
    try:
        return bcrypt.checkpw(_encode_secret(plain_password), hashed_password.encode("utf-8"))
    except (ValueError, TypeError):
        return False


# =========================================================
# JWT 令牌
# =========================================================
def _encode_token(data: dict, expires_delta: timedelta) -> str:
    """签发 JWT：附带 iat / jti 防重放与追踪"""
    now = datetime.now(UTC)
    to_encode = {
        **data,
        "iat": now,
        "jti": uuid.uuid4().hex,
        "exp": now + expires_delta,
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_access_token(user_id: int, role: str, expires_delta: timedelta | None = None) -> str:
    expire = expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return _encode_token({"sub": str(user_id), "role": role, "type": "access"}, expire)


def create_refresh_token(user_id: int, expires_delta: timedelta | None = None) -> str:
    expire = expires_delta or timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    return _encode_token({"sub": str(user_id), "type": "refresh"}, expire)


def decode_token(token: str) -> dict:
    """解析并校验 JWT，失败抛出 JWTError"""
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
