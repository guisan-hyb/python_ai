"""
统计路由：仪表盘
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from dependencies import get_current_user
from models import UserDB
from schemas import ResponseModel
from services.stats import StatsService

router = APIRouter(prefix="/stats", tags=["数据统计"])


@router.get("/dashboard", response_model=ResponseModel, summary="仪表盘统计数据")
async def dashboard(
    db: AsyncSession = Depends(get_db),
    _user: UserDB = Depends(get_current_user),
):
    data = await StatsService.dashboard(db)
    return ResponseModel.success(data=data)
