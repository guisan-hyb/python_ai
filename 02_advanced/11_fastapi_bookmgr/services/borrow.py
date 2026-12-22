"""
借阅服务：借书 / 还书 / 续借 / 逾期检测 / 记录查询
"""
from datetime import date, timedelta

from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from config import settings
from exceptions import BusinessException
from models import (
    BookDB,
    BorrowDB,
    BorrowStatus,
    UserDB,
    UserRole,
)
from schemas import BorrowOut


def _today() -> date:
    """业务日期(服务器本地日期)"""
    return date.today()


class BorrowService:
    # ============ 核心流程 ============
    @staticmethod
    async def borrow_book(db: AsyncSession, user: UserDB, book_id: int) -> BorrowDB:
        """借书：校验库存、在借上限、是否已有逾期未还"""
        result = await db.execute(select(BookDB).where(BookDB.id == book_id))
        book = result.scalar_one_or_none()
        if book is None:
            raise BusinessException(code=404, msg="图书不存在")
        if book.available_stock <= 0:
            raise BusinessException(code=400, msg=f"《{book.name}》暂无可借库存")

        # 该读者当前在借数量(含逾期)
        active_cnt = (
            await db.execute(
                select(func.count())
                .select_from(BorrowDB)
                .where(
                    BorrowDB.user_id == user.id,
                    BorrowDB.status.in_([BorrowStatus.BORROWED, BorrowStatus.OVERDUE]),
                )
            )
        ).scalar_one()
        if active_cnt >= settings.MAX_BORROW_COUNT:
            raise BusinessException(
                code=400, msg=f"已达到同时借阅上限({settings.MAX_BORROW_COUNT}本)，请先归还"
            )

        # 存在逾期未还记录时禁止再借
        overdue_cnt = (
            await db.execute(
                select(func.count())
                .select_from(BorrowDB)
                .where(
                    BorrowDB.user_id == user.id,
                    BorrowDB.status == BorrowStatus.OVERDUE,
                )
            )
        ).scalar_one()
        if overdue_cnt > 0:
            raise BusinessException(code=400, msg="您有逾期未还图书，请先归还并结清罚款")

        today = _today()
        borrow = BorrowDB(
            user_id=user.id,
            book_id=book.id,
            borrow_date=today,
            due_date=today + timedelta(days=settings.MAX_BORROW_DAYS),
            status=BorrowStatus.BORROWED,
        )
        book.available_stock -= 1
        db.add(borrow)
        await db.commit()
        await db.refresh(borrow)
        return borrow

    @staticmethod
    async def return_book(db: AsyncSession, current_user: UserDB, borrow_id: int) -> BorrowDB:
        """还书：读者本人或管理员/馆员可操作；自动计算逾期罚款"""
        result = await db.execute(
            select(BorrowDB).options(selectinload(BorrowDB.book)).where(BorrowDB.id == borrow_id)
        )
        borrow = result.scalar_one_or_none()
        if borrow is None:
            raise BusinessException(code=404, msg="借阅记录不存在")
        if current_user.role not in (UserRole.ADMIN, UserRole.LIBRARIAN) and borrow.user_id != current_user.id:
            raise BusinessException(code=403, msg="只能归还自己的借阅记录")
        if borrow.status in (BorrowStatus.RETURNED, BorrowStatus.RETURNED_LATE):
            raise BusinessException(code=400, msg="该记录已归还，请勿重复操作")

        today = _today()
        borrow.return_date = today
        overdue_days = (today - borrow.due_date).days
        if overdue_days > 0:
            borrow.fine_amount = round(overdue_days * settings.FINE_PER_DAY, 2)
            borrow.status = BorrowStatus.RETURNED_LATE
        else:
            borrow.fine_amount = 0.0
            borrow.status = BorrowStatus.RETURNED

        book = borrow.book
        if book is not None and book.available_stock < book.total_stock:
            book.available_stock += 1

        await db.commit()
        await db.refresh(borrow)
        return borrow

    @staticmethod
    async def renew_book(db: AsyncSession, current_user: UserDB, borrow_id: int) -> BorrowDB:
        """续借：仅未逾期且未超续借次数的记录可续借"""
        result = await db.execute(
            select(BorrowDB).options(selectinload(BorrowDB.book)).where(BorrowDB.id == borrow_id)
        )
        borrow = result.scalar_one_or_none()
        if borrow is None:
            raise BusinessException(code=404, msg="借阅记录不存在")
        if current_user.role not in (UserRole.ADMIN, UserRole.LIBRARIAN) and borrow.user_id != current_user.id:
            raise BusinessException(code=403, msg="只能续借自己的借阅记录")
        if borrow.status not in (BorrowStatus.BORROWED,):
            raise BusinessException(code=400, msg="当前状态不可续借")
        if _today() > borrow.due_date:
            raise BusinessException(code=400, msg="已逾期，不能续借，请先归还")
        if borrow.renew_count >= settings.MAX_RENEW_COUNT:
            raise BusinessException(code=400, msg=f"最多续借 {settings.MAX_RENEW_COUNT} 次")

        borrow.due_date = borrow.due_date + timedelta(days=settings.RENEW_DAYS)
        borrow.renew_count += 1
        await db.commit()
        await db.refresh(borrow)
        return borrow

    # ============ 查询 ============
    @staticmethod
    async def sweep_overdue(db: AsyncSession) -> int:
        """状态巡检：把已到期未还的 borrowed 记录置为 overdue，返回影响条数"""
        result = await db.execute(
            update(BorrowDB)
            .where(
                BorrowDB.status == BorrowStatus.BORROWED,
                BorrowDB.due_date < _today(),
            )
            .values(status=BorrowStatus.OVERDUE)
        )
        await db.commit()
        return result.rowcount or 0

    @staticmethod
    async def list_borrows(
        db: AsyncSession,
        page: int,
        page_size: int,
        status: str = "",
        keyword: str = "",
    ) -> tuple[list[BorrowOut], int]:
        """管理员/馆员视角：全量借阅记录，支持状态过滤 + 书名/用户名/ISBN 模糊检索"""
        await BorrowService.sweep_overdue(db)

        base = select(BorrowDB).join(UserDB, BorrowDB.user_id == UserDB.id).join(
            BookDB, BorrowDB.book_id == BookDB.id
        )
        filters = []
        if status:
            filters.append(BorrowDB.status == status)
        if keyword:
            kw = f"%{keyword.strip()}%"
            filters.append(
                BookDB.name.like(kw)
                | UserDB.username.like(kw)
                | BookDB.isbn.like(kw)
            )

        count_stmt = select(func.count()).select_from(base.subquery()).where(*filters)
        total = (await db.execute(count_stmt)).scalar_one()

        stmt = (
            base.add_columns(
                UserDB.username,
                BookDB.name.label("book_name"),
                BookDB.isbn,
            )
            .where(*filters)
            .order_by(BorrowDB.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        rows = (await db.execute(stmt)).all()
        return [
            BorrowOut.model_validate(
                {
                    "id": b.id,
                    "user_id": b.user_id,
                    "username": username,
                    "book_id": b.book_id,
                    "book_name": book_name,
                    "isbn": isbn,
                    "borrow_date": b.borrow_date,
                    "due_date": b.due_date,
                    "return_date": b.return_date,
                    "status": b.status,
                    "renew_count": b.renew_count,
                    "fine_amount": b.fine_amount,
                    "created_at": b.created_at,
                }
            )
            for b, username, book_name, isbn in rows
        ], total

    @staticmethod
    async def my_borrows(
        db: AsyncSession, user: UserDB, page: int, page_size: int, status: str = ""
    ) -> tuple[list[BorrowOut], int]:
        """读者视角：我的借阅记录"""
        await BorrowService.sweep_overdue(db)

        base = (
            select(BorrowDB, UserDB.username, BookDB.name.label("book_name"), BookDB.isbn)
            .join(UserDB, BorrowDB.user_id == UserDB.id)
            .join(BookDB, BorrowDB.book_id == BookDB.id)
            .where(BorrowDB.user_id == user.id)
        )
        if status:
            base = base.where(BorrowDB.status == status)

        count_stmt = select(func.count()).select_from(base.subquery())
        total = (await db.execute(count_stmt)).scalar_one()

        stmt = (
            base.order_by(BorrowDB.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        rows = (await db.execute(stmt)).all()
        return [
            BorrowOut.model_validate(
                {
                    "id": b.id,
                    "user_id": b.user_id,
                    "username": username,
                    "book_id": b.book_id,
                    "book_name": book_name,
                    "isbn": isbn,
                    "borrow_date": b.borrow_date,
                    "due_date": b.due_date,
                    "return_date": b.return_date,
                    "status": b.status,
                    "renew_count": b.renew_count,
                    "fine_amount": b.fine_amount,
                    "created_at": b.created_at,
                }
            )
            for b, username, book_name, isbn in rows
        ], total
