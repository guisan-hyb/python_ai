"""
图书服务：增删改查 + 多条件检索分页
"""
from datetime import date

from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from exceptions import BusinessException
from models import BookDB, CategoryDB
from schemas import BookCreateIn, BookUpdateIn


class BookService:
    @staticmethod
    async def _get_book(db: AsyncSession, book_id: int) -> BookDB:
        result = await db.execute(
            select(BookDB)
            .options(selectinload(BookDB.category))
            .where(BookDB.id == book_id)
        )
        book = result.scalar_one_or_none()
        if book is None:
            raise BusinessException(code=404, msg="图书不存在")
        return book

    @staticmethod
    async def create_book(db: AsyncSession, data: BookCreateIn) -> BookDB:
        dup = await db.execute(select(BookDB).where(BookDB.isbn == data.isbn))
        if dup.scalar_one_or_none():
            raise BusinessException(code=400, msg=f"ISBN {data.isbn} 已存在")

        if data.category_id is not None:
            c = await db.execute(select(CategoryDB).where(CategoryDB.id == data.category_id))
            if c.scalar_one_or_none() is None:
                raise BusinessException(code=400, msg="所选分类不存在")

        book = BookDB(
            isbn=data.isbn,
            name=data.name,
            author=data.author,
            publisher=data.publisher,
            publish_date=data.publish_date,
            price=data.price,
            category_id=data.category_id,
            total_stock=data.total_stock,
            available_stock=data.total_stock,
            cover_url=data.cover_url,
            description=data.description,
        )
        db.add(book)
        await db.commit()

        # 重新以 selectinload 加载分类关联，避免响应序列化时触发异步懒加载
        result = await db.execute(
            select(BookDB)
            .options(selectinload(BookDB.category))
            .where(BookDB.id == book.id)
        )
        return result.scalar_one()

    @staticmethod
    async def update_book(db: AsyncSession, book_id: int, data: BookUpdateIn) -> BookDB:
        book = await BookService._get_book(db, book_id)
        patch = data.model_dump(exclude_unset=True)

        # ISBN 唯一性检查(排除自身)
        if patch.get("isbn") and patch["isbn"] != book.isbn:
            dup = await db.execute(
                select(BookDB).where(BookDB.isbn == patch["isbn"], BookDB.id != book_id)
            )
            if dup.scalar_one_or_none():
                raise BusinessException(code=400, msg=f"ISBN {patch['isbn']} 已被其他图书使用")

        if "category_id" in patch and patch["category_id"] is not None:
            c = await db.execute(select(CategoryDB).where(CategoryDB.id == patch["category_id"]))
            if c.scalar_one_or_none() is None:
                raise BusinessException(code=400, msg="所选分类不存在")

        # 馆藏总量调整时，同步维护可借数量(不得小于已借出数量)
        if "total_stock" in patch:
            borrowed = book.total_stock - book.available_stock
            if patch["total_stock"] < borrowed:
                raise BusinessException(
                    code=400, msg=f"馆藏总量不能小于已借出数量({borrowed})"
                )
            patch["available_stock"] = patch["total_stock"] - borrowed

        for field, value in patch.items():
            setattr(book, field, value)
        await db.commit()

        # 重新以 selectinload 加载分类关联
        result = await db.execute(
            select(BookDB)
            .options(selectinload(BookDB.category))
            .where(BookDB.id == book_id)
        )
        return result.scalar_one()

    @staticmethod
    async def get_book(db: AsyncSession, book_id: int) -> BookDB:
        return await BookService._get_book(db, book_id)

    @staticmethod
    async def list_books(
        db: AsyncSession,
        page: int,
        page_size: int,
        keyword: str = "",
        category_id: int | None = None,
    ) -> tuple[list[BookDB], int]:
        """
        分页检索：支持书名/作者/ISBN 模糊搜索 + 分类过滤。
        使用 COUNT(*) 与 LIMIT 的高效分页，避免全表加载。
        """
        filters = []
        if keyword:
            like = f"%{keyword.strip()}%"
            filters.append(
                BookDB.name.like(like)
                | BookDB.author.like(like)
                | BookDB.isbn.like(like)
            )
        if category_id is not None:
            filters.append(BookDB.category_id == category_id)

        count_stmt = select(func.count()).select_from(BookDB).where(*filters)
        total = (await db.execute(count_stmt)).scalar_one()

        stmt = (
            select(BookDB)
            .options(selectinload(BookDB.category))
            .where(*filters)
            .order_by(BookDB.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = (await db.execute(stmt)).scalars().all()
        return items, total

    @staticmethod
    async def delete_book(db: AsyncSession, book_id: int) -> None:
        await BookService._get_book(db, book_id)
        await db.execute(delete(BookDB).where(BookDB.id == book_id))
        await db.commit()
