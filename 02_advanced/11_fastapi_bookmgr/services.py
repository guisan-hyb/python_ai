from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from database import BookDB
from schemas import BookCreate
from exceptions import BusinessException


class BookService:
    @staticmethod
    async def create_book(db: AsyncSession, book_in: BookCreate) -> BookDB:
        db_book = BookDB(name=book_in.name, price=book_in.price)
        db.add(db_book)
        await db.commit()
        await db.refresh(db_book)
        return db_book

    @staticmethod
    async def get_book_by_id(db: AsyncSession, book_id: int) -> BookDB:
        res = await db.execute(select(BookDB).where(BookDB.id == book_id))
        book = res.scalar_one_or_none()
        if not book:
            raise BusinessException(code=404, msg="图书不存在")
        return book

    @staticmethod
    async def list_book(db: AsyncSession, page: int, page_size: int):
        offset = (page - 1) * page_size
        count_res = await db.execute(select(BookDB))
        total = len(count_res.scalars().all())
        stmt = select(BookDB).offset(offset).limit(page_size)
        res = await db.execute(stmt)
        items = res.scalars().all()
        return items, total

    @staticmethod
    async def delete_book(db: AsyncSession, book_id: int):
        book = await BookService.get_book_by_id(db, book_id)
        await db.execute(delete(BookDB).where(BookDB.id == book.id))
        await db.commit()