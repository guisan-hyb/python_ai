"""
借阅路由：借书 / 还书 / 续借 / 记录查询
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from dependencies import get_current_user, require_roles
from models import UserDB
from schemas import (
    ResponseModel,
    BorrowCreateIn,
    BorrowOut,
    BorrowPageResp,
)
from services.borrow import BorrowService

router = APIRouter(prefix="/borrows", tags=["借阅管理"])


@router.post("", response_model=ResponseModel, summary="借书")
async def borrow_book(
    data: BorrowCreateIn,
    db: AsyncSession = Depends(get_db),
    user: UserDB = Depends(get_current_user),
):
    borrow = await BorrowService.borrow_book(db, user, data.book_id)
    return ResponseModel.success(data=BorrowOut.model_validate(borrow), msg="借阅成功")


@router.post("/{borrow_id}/return", response_model=ResponseModel, summary="还书")
async def return_book(
    borrow_id: int,
    db: AsyncSession = Depends(get_db),
    user: UserDB = Depends(get_current_user),
):
    borrow = await BorrowService.return_book(db, user, borrow_id)
    fine = borrow.fine_amount
    msg = f"归还成功" + (f"，逾期罚款 ¥{fine:.2f}" if fine > 0 else "")
    return ResponseModel.success(data=BorrowOut.model_validate(borrow), msg=msg)


@router.post("/{borrow_id}/renew", response_model=ResponseModel, summary="续借")
async def renew_book(
    borrow_id: int,
    db: AsyncSession = Depends(get_db),
    user: UserDB = Depends(get_current_user),
):
    borrow = await BorrowService.renew_book(db, user, borrow_id)
    return ResponseModel.success(
        data=BorrowOut.model_validate(borrow),
        msg=f"续借成功，应还日期 {borrow.due_date.isoformat()}",
    )


@router.get("", response_model=ResponseModel, summary="全部借阅记录(馆员/管理员)")
async def list_borrows(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status: str = Query("", description="状态过滤: borrowed/overdue/returned/returned_late"),
    keyword: str = Query("", description="书名/用户名/ISBN模糊搜索"),
    db: AsyncSession = Depends(get_db),
    _user: UserDB = Depends(require_roles("admin", "librarian")),
):
    items, total = await BorrowService.list_borrows(db, page, page_size, status, keyword)
    data = BorrowPageResp(list=items, total=total, page=page, page_size=page_size)
    return ResponseModel.success(data=data)


@router.get("/my", response_model=ResponseModel, summary="我的借阅记录")
async def my_borrows(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status: str = Query(""),
    db: AsyncSession = Depends(get_db),
    user: UserDB = Depends(get_current_user),
):
    items, total = await BorrowService.my_borrows(db, user, page, page_size, status)
    data = BorrowPageResp(list=items, total=total, page=page, page_size=page_size)
    return ResponseModel.success(data=data)
