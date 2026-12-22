"""
认证路由：注册 / 登录 / 刷新 / 当前用户 / 修改密码
"""
from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from dependencies import get_current_user
from models import UserDB
from schemas import (
    ResponseModel,
    RegisterIn,
    TokenResp,
    RefreshIn,
    UserOut,
    ChangePasswordIn,
)
from services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/register", response_model=ResponseModel, summary="注册账号")
async def register(data: RegisterIn, db: AsyncSession = Depends(get_db)):
    user = await AuthService.register(db, data)
    return ResponseModel.success(
        data=UserOut.model_validate(user), msg="注册成功，请登录"
    )


@router.post("/login", response_model=ResponseModel, summary="登录(表单)")
async def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    token = await AuthService.login(db, form.username, form.password)
    return ResponseModel.success(data=token, msg="登录成功")


@router.post("/refresh", response_model=ResponseModel, summary="刷新访问令牌")
async def refresh(data: RefreshIn, db: AsyncSession = Depends(get_db)):
    token = await AuthService.refresh(db, data.refresh_token)
    return ResponseModel.success(data=token, msg="刷新成功")


@router.get("/me", response_model=ResponseModel, summary="当前登录用户信息")
async def me(user: UserDB = Depends(get_current_user)):
    return ResponseModel.success(data=UserOut.model_validate(user))


@router.post("/change-password", response_model=ResponseModel, summary="修改密码")
async def change_password(
    data: ChangePasswordIn,
    db: AsyncSession = Depends(get_db),
    user: UserDB = Depends(get_current_user),
):
    await AuthService.change_password(db, user, data)
    return ResponseModel.success(msg="密码修改成功")
