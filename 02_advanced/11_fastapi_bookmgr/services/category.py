"""
分类服务
"""
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions import BusinessException
from models import CategoryDB, BookDB
from schemas import CategoryCreateIn, CategoryUpdateIn


class CategoryService:
    @staticmethod
    async def list_categories(db: AsyncSession, keyword: str = "") -> list[CategoryDB]:
        """分类列表(带图书数量)"""
        stmt = (
            select(CategoryDB, func.count(BookDB.id).label("book_count"))
            .outerjoin(BookDB, BookDB.category_id == CategoryDB.id)
            .group_by(CategoryDB.id)
            .order_by(CategoryDB.id.asc())
        )
        if keyword:
            stmt = stmt.where(CategoryDB.name.like(f"%{keyword.strip()}%"))
        rows = (await db.execute(stmt)).all()
        return [{"id": c.id, "name": c.name, "description": c.description,
                 "book_count": cnt} for c, cnt in rows]

    @staticmethod
    async def create_category(db: AsyncSession, data: CategoryCreateIn) -> CategoryDB:
        dup = await db.execute(select(CategoryDB).where(CategoryDB.name == data.name))
        if dup.scalar_one_or_none():
            raise BusinessException(code=400, msg="分类名称已存在")
        cat = CategoryDB(name=data.name, description=data.description)
        db.add(cat)
        await db.commit()
        await db.refresh(cat)
        return cat

    @staticmethod
    async def update_category(
        db: AsyncSession, category_id: int, data: CategoryUpdateIn
    ) -> CategoryDB:
        result = await db.execute(select(CategoryDB).where(CategoryDB.id == category_id))
        cat = result.scalar_one_or_none()
        if cat is None:
            raise BusinessException(code=404, msg="分类不存在")

        patch = data.model_dump(exclude_unset=True)
        if patch.get("name") and patch["name"] != cat.name:
            dup = await db.execute(
                select(CategoryDB).where(CategoryDB.name == patch["name"], CategoryDB.id != category_id)
            )
            if dup.scalar_one_or_none():
                raise BusinessException(code=400, msg="分类名称已存在")

        for field, value in patch.items():
            setattr(cat, field, value)
        await db.commit()
        await db.refresh(cat)
        return cat

    @staticmethod
    async def delete_category(db: AsyncSession, category_id: int) -> None:
        result = await db.execute(select(CategoryDB).where(CategoryDB.id == category_id))
        cat = result.scalar_one_or_none()
        if cat is None:
            raise BusinessException(code=404, msg="分类不存在")

        cnt = (
            await db.execute(
                select(func.count()).select_from(BookDB).where(BookDB.category_id == category_id)
            )
        ).scalar_one()
        if cnt > 0:
            raise BusinessException(code=400, msg=f"该分类下还有 {cnt} 本图书，无法删除")

        await db.execute(delete(CategoryDB).where(CategoryDB.id == category_id))
        await db.commit()
