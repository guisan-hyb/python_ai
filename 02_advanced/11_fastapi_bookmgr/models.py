"""
ORM 数据模型定义
包含四张核心表：用户表、分类表、图书表、借阅记录表。
所有主外键、索引、约束统一在此声明，供 create_all 与 Alembic 迁移共用。
"""
from datetime import datetime, date, UTC

from sqlalchemy import (
    String,
    Integer,
    Float,
    Date,
    DateTime,
    Boolean,
    Text,
    ForeignKey,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


def utcnow() -> datetime:
    """统一的时间戳函数(UTC)，避免各表时间格式不一致"""
    return datetime.now(UTC)


# =========================================================
# 用户角色常量
# =========================================================
class UserRole:
    ADMIN = "admin"        # 管理员：全部权限
    LIBRARIAN = "librarian"  # 馆员：图书/借阅/分类管理
    READER = "reader"      # 读者：借还书、个人信息


class UserStatus:
    ACTIVE = "active"
    DISABLED = "disabled"


# =========================================================
# 用户表
# =========================================================
class UserDB(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    real_name: Mapped[str] = mapped_column(String(50), nullable=False, default="")
    email: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    role: Mapped[str] = mapped_column(String(20), nullable=False, default=UserRole.READER)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=UserStatus.ACTIVE)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    borrows: Mapped[list["BorrowDB"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


# =========================================================
# 分类表
# =========================================================
class CategoryDB(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    description: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    books: Mapped[list["BookDB"]] = relationship(back_populates="category")


# =========================================================
# 图书表
# =========================================================
class BookDB(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    isbn: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    author: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    publisher: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    publish_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    price: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL"), index=True, nullable=True
    )
    total_stock: Mapped[int] = mapped_column(Integer, nullable=False, default=1)   # 馆藏总量
    available_stock: Mapped[int] = mapped_column(Integer, nullable=False, default=1)  # 可借数量
    cover_url: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    category: Mapped[CategoryDB | None] = relationship(back_populates="books")
    borrows: Mapped[list["BorrowDB"]] = relationship(back_populates="book", cascade="all, delete-orphan")

    # 常用检索组合索引：分类 + 名称模糊查询
    __table_args__ = (
        Index("ix_books_category_name", "category_id", "name"),
    )


# =========================================================
# 借阅记录表
# =========================================================
class BorrowStatus:
    BORROWED = "borrowed"          # 借出中
    RETURNED = "returned"          # 已按时归还
    RETURNED_LATE = "returned_late"  # 逾期归还(已产生罚款)
    OVERDUE = "overdue"            # 已逾期未还


class BorrowDB(Base):
    __tablename__ = "borrows"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="CASCADE"), index=True, nullable=False
    )
    borrow_date: Mapped[date] = mapped_column(Date, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    return_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), index=True, nullable=False, default=BorrowStatus.BORROWED)
    renew_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    fine_amount: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)  # 罚款金额(元)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped[UserDB] = relationship(back_populates="borrows")
    book: Mapped[BookDB] = relationship(back_populates="borrows")

    __table_args__ = (
        Index("ix_borrows_user_status", "user_id", "status"),
        Index("ix_borrows_book_status", "book_id", "status"),
    )
