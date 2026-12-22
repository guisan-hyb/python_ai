"""
用户管理路由(仅管理员)
"""
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from dependencies import require_roles
from models import UserDB
from schemas import (
    ResponseModel,
    UserCreateIn,
    UserUpdateIn,
    UserOut,
    UserPageResp,
)
from services.user import UserService

router = APIRouter(prefix="/users", tags=["用户管理"])


class ResetPasswordIn(BaseModel):
    new_password: str = Field(min_length=6, max_length=64)


@router.get("", response_model=ResponseModel, summary="用户分页列表")
async def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    keyword: str = Query(""),
    db: AsyncSession = Depends(get_db),
    _user: UserDB = Depends(require_roles("admin")),
):
    items, total = await UserService.list_users(db, page, page_size, keyword)
    data = UserPageResp(
        list=[UserOut.model_validate(x) for x in items],
        total=total,
        page=page,
        page_size=page_size,
    )
    return ResponseModel.success(data=data)


@router.post("", response_model=ResponseModel, summary="新建用户")
async def create_user(
    data: UserCreateIn,
    db: AsyncSession = Depends(get_db),
    _user: UserDB = Depends(require_roles("admin")),
):
    user = await UserService.create_user(db, data)
    return ResponseModel.success(data=UserOut.model_validate(user), msg="创建成功")


@router.put("/{user_id}", response_model=ResponseModel, summary="更新用户")
async def update_user(
    user_id: int,
    data: UserUpdateIn,
    db: AsyncSession = Depends(get_db),
    _user: UserDB = Depends(require_roles("admin")),
):
    user = await UserService.update_user(db, user_id, data)
    return ResponseModel.success(data=UserOut.model_validate(user), msg="更新成功")


@router.post("/{user_id}/reset-password", response_model=ResponseModel, summary="重置密码")
async def reset_password(
    user_id: int,
    data: ResetPasswordIn,
    db: AsyncSession = Depends(get_db),
    _user: UserDB = Depends(require_roles("admin")),
):
    await UserService.reset_password(db, user_id, data.new_password)
    return ResponseModel.success(msg="密码已重置")


@router.delete("/{user_id}", response_model=ResponseModel, summary="删除用户")
async def delete_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    _user: UserDB = Depends(require_roles("admin")),
):
    await UserService.delete_user(db, user_id)
    return ResponseModel.success(msg="删除成功")
