"""
图书路由：增删改查 + 多条件检索
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from dependencies import require_roles
from models import BookDB, UserDB
from schemas import (
    ResponseModel,
    BookCreateIn,
    BookUpdateIn,
    BookOut,
    BookPageResp,
)
from services.book import BookService

router = APIRouter(prefix="/books", tags=["图书管理"])


def _to_out(book: BookDB) -> BookOut:
    return BookOut(
        id=book.id,
        isbn=book.isbn,
        name=book.name,
        author=book.author,
        publisher=book.publisher,
        publish_date=book.publish_date,
        price=book.price,
        category_id=book.category_id,
        category_name=book.category.name if book.category else None,
        total_stock=book.total_stock,
        available_stock=book.available_stock,
        cover_url=book.cover_url,
        description=book.description,
        created_at=book.created_at,
    )


@router.post("", response_model=ResponseModel, summary="新增图书")
async def create_book(
    data: BookCreateIn,
    db: AsyncSession = Depends(get_db),
    _user: UserDB = Depends(require_roles("admin", "librarian")),
):
    book = await BookService.create_book(db, data)
    return ResponseModel.success(data=_to_out(book), msg="新增成功")


@router.get("", response_model=ResponseModel, summary="分页检索图书")
async def list_books(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    keyword: str = Query("", description="书名/作者/ISBN模糊搜索"),
    category_id: int | None = Query(None, description="按分类过滤"),
    db: AsyncSession = Depends(get_db),
    _user: UserDB = Depends(require_roles("admin", "librarian", "reader")),
):
    items, total = await BookService.list_books(db, page, page_size, keyword, category_id)
    data = BookPageResp(
        list=[_to_out(x) for x in items], total=total, page=page, page_size=page_size
    )
    return ResponseModel.success(data=data)


@router.get("/{book_id}", response_model=ResponseModel, summary="图书详情")
async def get_book(
    book_id: int,
    db: AsyncSession = Depends(get_db),
    _user: UserDB = Depends(require_roles("admin", "librarian", "reader")),
):
    book = await BookService.get_book(db, book_id)
    return ResponseModel.success(data=_to_out(book))


@router.put("/{book_id}", response_model=ResponseModel, summary="更新图书")
async def update_book(
    book_id: int,
    data: BookUpdateIn,
    db: AsyncSession = Depends(get_db),
    _user: UserDB = Depends(require_roles("admin", "librarian")),
):
    book = await BookService.update_book(db, book_id, data)
    return ResponseModel.success(data=_to_out(book), msg="更新成功")


@router.delete("/{book_id}", response_model=ResponseModel, summary="删除图书")
async def delete_book(
    book_id: int,
    db: AsyncSession = Depends(get_db),
    _user: UserDB = Depends(require_roles("admin", "librarian")),
):
    await BookService.delete_book(db, book_id)
    return ResponseModel.success(msg="删除成功")
