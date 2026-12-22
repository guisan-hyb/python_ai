"""
统计服务：仪表盘核心数据
"""
from datetime import date, timedelta

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from models import BookDB, BorrowDB, BorrowStatus, CategoryDB, UserDB, UserStatus
from schemas import DashboardOut, TrendItem


class StatsService:
    @staticmethod
    async def dashboard(db: AsyncSession) -> DashboardOut:
        """汇总仪表盘数据：核心指标 + 近30天借阅趋势 + 分类分布 + 热门图书"""
        today = date.today()
        month_ago = today - timedelta(days=29)

        # ---- 基础计数 ----
        total_books = (await db.execute(select(func.count(BookDB.id)))).scalar_one()
        available_books = (
            await db.execute(select(func.coalesce(func.sum(BookDB.available_stock), 0)))
        ).scalar_one()
        total_users = (await db.execute(select(func.count(UserDB.id)))).scalar_one()
        active_users = (
            await db.execute(
                select(func.count(UserDB.id)).where(UserDB.status == UserStatus.ACTIVE)
            )
        ).scalar_one()
        total_categories = (await db.execute(select(func.count(CategoryDB.id)))).scalar_one()

        active_borrows = (
            await db.execute(
                select(func.count(BorrowDB.id)).where(
                    BorrowDB.status.in_([BorrowStatus.BORROWED, BorrowStatus.OVERDUE])
                )
            )
        ).scalar_one()
        overdue_borrows = (
            await db.execute(
                select(func.count(BorrowDB.id)).where(BorrowDB.status == BorrowStatus.OVERDUE)
            )
        ).scalar_one()
        today_borrows = (
            await db.execute(
                select(func.count(BorrowDB.id)).where(BorrowDB.borrow_date == today)
            )
        ).scalar_one()
        today_returns = (
            await db.execute(
                select(func.count(BorrowDB.id)).where(BorrowDB.return_date == today)
            )
        ).scalar_one()
        total_fines = (
            await db.execute(
                select(func.coalesce(func.sum(BorrowDB.fine_amount), 0)).where(
                    BorrowDB.status == BorrowStatus.RETURNED_LATE
                )
            )
        ).scalar_one()

        # ---- 近30天借阅趋势 ----
        rows = (
            await db.execute(
                select(func.date(BorrowDB.borrow_date).label("d"), func.count(BorrowDB.id))
                .where(BorrowDB.borrow_date >= month_ago)
                .group_by("d")
                .order_by("d")
            )
        ).all()
        count_by_date = {d: cnt for d, cnt in rows}
        trend = [
            TrendItem(date=(month_ago + timedelta(days=i)).isoformat(),
                      count=count_by_date.get(month_ago + timedelta(days=i), 0))
            for i in range(30)
        ]

        # ---- 分类分布 ----
        cat_rows = (
            await db.execute(
                select(CategoryDB.name, func.count(BookDB.id))
                .outerjoin(BookDB, BookDB.category_id == CategoryDB.id)
                .group_by(CategoryDB.id)
                .order_by(func.count(BookDB.id).desc())
            )
        ).all()
        category_distribution = [{"name": name, "value": cnt} for name, cnt in cat_rows]

        # ---- 热门图书 Top5 ----
        hot_rows = (
            await db.execute(
                select(BookDB.name, func.count(BorrowDB.id).label("cnt"))
                .join(BorrowDB, BorrowDB.book_id == BookDB.id)
                .group_by(BookDB.id)
                .order_by(func.count(BorrowDB.id).desc())
                .limit(5)
            )
        ).all()
        hot_books = [{"name": name, "value": cnt} for name, cnt in hot_rows]

        return DashboardOut(
            total_books=total_books,
            available_books=available_books,
            total_users=total_users,
            active_users=active_users,
            total_categories=total_categories,
            active_borrows=active_borrows,
            overdue_borrows=overdue_borrows,
            today_borrows=today_borrows,
            today_returns=today_returns,
            total_fines=round(float(total_fines), 2),
            borrow_trend=trend,
            category_distribution=category_distribution,
            hot_books=hot_books,
        )
