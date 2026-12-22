"""
分类路由
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from dependencies import require_roles
from models import UserDB
from schemas import (
    ResponseModel,
    CategoryCreateIn,
    CategoryUpdateIn,
)
from services.category import CategoryService

router = APIRouter(prefix="/categories", tags=["分类管理"])


@router.get("", response_model=ResponseModel, summary="分类列表(含图书数量)")
async def list_categories(
    keyword: str = Query(""),
    db: AsyncSession = Depends(get_db),
    _user: UserDB = Depends(require_roles("admin", "librarian", "reader")),
):
    data = await CategoryService.list_categories(db, keyword)
    return ResponseModel.success(data=data)


@router.post("", response_model=ResponseModel, summary="新增分类")
async def create_category(
    data: CategoryCreateIn,
    db: AsyncSession = Depends(get_db),
    _user: UserDB = Depends(require_roles("admin", "librarian")),
):
    cat = await CategoryService.create_category(db, data)
    return ResponseModel.success(
        data={"id": cat.id, "name": cat.name, "description": cat.description, "book_count": 0},
        msg="新增成功",
    )


@router.put("/{category_id}", response_model=ResponseModel, summary="更新分类")
async def update_category(
    category_id: int,
    data: CategoryUpdateIn,
    db: AsyncSession = Depends(get_db),
    _user: UserDB = Depends(require_roles("admin", "librarian")),
):
    cat = await CategoryService.update_category(db, category_id, data)
    return ResponseModel.success(msg="更新成功")


@router.delete("/{category_id}", response_model=ResponseModel, summary="删除分类")
async def delete_category(
    category_id: int,
    db: AsyncSession = Depends(get_db),
    _user: UserDB = Depends(require_roles("admin", "librarian")),
):
    await CategoryService.delete_category(db, category_id)
    return ResponseModel.success(msg="删除成功")
