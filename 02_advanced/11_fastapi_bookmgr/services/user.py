"""
用户管理服务(管理员)：分页查询 / 新建 / 更新 / 删除 / 重置密码
"""
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions import BusinessException
from models import UserDB, UserStatus
from schemas import UserCreateIn, UserUpdateIn
from security import hash_password


class UserService:
    @staticmethod
    async def list_users(
        db: AsyncSession, page: int, page_size: int, keyword: str = ""
    ) -> tuple[list[UserDB], int]:
        filters = []
        if keyword:
            kw = f"%{keyword.strip()}%"
            filters.append(
                UserDB.username.like(kw)
                | UserDB.real_name.like(kw)
                | UserDB.email.like(kw)
            )
        total = (
            await db.execute(
                select(func.count()).select_from(UserDB).where(*filters)
            )
        ).scalar_one()
        stmt = (
            select(UserDB)
            .where(*filters)
            .order_by(UserDB.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = (await db.execute(stmt)).scalars().all()
        return items, total

    @staticmethod
    async def create_user(db: AsyncSession, data: UserCreateIn) -> UserDB:
        dup = await db.execute(
            select(UserDB).where(
                (UserDB.username == data.username) | (UserDB.email == data.email)
            )
        )
        if dup.scalar_one_or_none():
            raise BusinessException(code=400, msg="用户名或邮箱已存在")

        user = UserDB(
            username=data.username,
            password_hash=hash_password(data.password),
            real_name=data.real_name,
            email=data.email,
            phone=data.phone,
            role=data.role,
            status=UserStatus.ACTIVE,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user

    @staticmethod
    async def update_user(db: AsyncSession, user_id: int, data: UserUpdateIn) -> UserDB:
        result = await db.execute(select(UserDB).where(UserDB.id == user_id))
        user = result.scalar_one_or_none()
        if user is None:
            raise BusinessException(code=404, msg="用户不存在")

        patch = data.model_dump(exclude_unset=True)
        if patch.get("email") and patch["email"] != user.email:
            dup = await db.execute(
                select(UserDB).where(UserDB.email == patch["email"], UserDB.id != user_id)
            )
            if dup.scalar_one_or_none():
                raise BusinessException(code=400, msg="邮箱已被其他用户使用")

        for field, value in patch.items():
            setattr(user, field, value)
        await db.commit()
        await db.refresh(user)
        return user

    @staticmethod
    async def reset_password(db: AsyncSession, user_id: int, new_password: str) -> None:
        result = await db.execute(select(UserDB).where(UserDB.id == user_id))
        user = result.scalar_one_or_none()
        if user is None:
            raise BusinessException(code=404, msg="用户不存在")
        user.password_hash = hash_password(new_password)
        await db.commit()

    @staticmethod
    async def delete_user(db: AsyncSession, user_id: int) -> None:
        result = await db.execute(select(UserDB).where(UserDB.id == user_id))
        user = result.scalar_one_or_none()
        if user is None:
            raise BusinessException(code=404, msg="用户不存在")
        await db.execute(delete(UserDB).where(UserDB.id == user_id))
        await db.commit()
