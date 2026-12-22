"""
Pydantic 数据校验模型
统一响应结构 + 各业务模块的请求/响应模型，全部带中文注释与校验规则。
"""
from datetime import date, datetime
from typing import Any, List, Optional

from pydantic import BaseModel, Field, field_validator, ConfigDict


# =========================================================
# 统一响应结构
# =========================================================
class ResponseModel(BaseModel):
    code: int = Field(description="业务码,200代表成功")
    msg: str
    data: Optional[Any] = None

    @classmethod
    def success(cls, data: Any = None, msg: str = "ok") -> "ResponseModel":
        return cls(code=200, msg=msg, data=data)

    @classmethod
    def fail(cls, code: int, msg: str, data: Any = None) -> "ResponseModel":
        return cls(code=code, msg=msg, data=data)


# =========================================================
# 认证模块
# =========================================================
class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=50, description="用户名,3-50位")
    password: str = Field(min_length=6, max_length=64, description="密码,6-64位")
    real_name: str = Field(min_length=1, max_length=50, description="真实姓名")
    email: str = Field(min_length=3, max_length=120, description="邮箱")
    phone: str = Field(default="", max_length=20, description="手机号,可选")

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        v = v.strip().lower()
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("邮箱格式不正确")
        return v


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=64)


class TokenResp(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="访问令牌有效期(秒)")
    refresh_token: str = Field(description="刷新令牌")


class RefreshIn(BaseModel):
    refresh_token: str = Field(min_length=10)


# =========================================================
# 用户模块
# =========================================================
class UserOut(BaseModel):
    id: int
    username: str
    real_name: str
    email: str
    phone: str
    role: str
    status: str
    last_login_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserCreateIn(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=64)
    real_name: str = Field(min_length=1, max_length=50)
    email: str = Field(min_length=3, max_length=120)
    phone: str = Field(default="", max_length=20)
    role: str = Field(default="reader", pattern="^(admin|librarian|reader)$")


class UserUpdateIn(BaseModel):
    real_name: Optional[str] = Field(default=None, min_length=1, max_length=50)
    email: Optional[str] = Field(default=None, min_length=3, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=20)
    role: Optional[str] = Field(default=None, pattern="^(admin|librarian|reader)$")
    status: Optional[str] = Field(default=None, pattern="^(active|disabled)$")


class ChangePasswordIn(BaseModel):
    old_password: str = Field(min_length=1, max_length=64)
    new_password: str = Field(min_length=6, max_length=64)


class UserPageResp(BaseModel):
    list: List[UserOut]
    total: int
    page: int
    page_size: int


# =========================================================
# 分类模块
# =========================================================
class CategoryCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=50, description="分类名称")
    description: str = Field(default="", max_length=200)


class CategoryUpdateIn(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=50)
    description: Optional[str] = Field(default=None, max_length=200)


class CategoryOut(BaseModel):
    id: int
    name: str
    description: str
    book_count: int = 0

    model_config = ConfigDict(from_attributes=True)


# =========================================================
# 图书模块
# =========================================================
class BookCreateIn(BaseModel):
    isbn: str = Field(min_length=10, max_length=20, description="ISBN,10-20位")
    name: str = Field(min_length=1, max_length=100, description="书名")
    author: str = Field(min_length=1, max_length=100, description="作者")
    publisher: str = Field(default="", max_length=100)
    publish_date: Optional[date] = None
    price: float = Field(gt=0, description="价格必须大于0")
    category_id: Optional[int] = None
    total_stock: int = Field(ge=1, le=9999, description="馆藏总量")
    cover_url: str = Field(default="", max_length=500)
    description: str = Field(default="", max_length=2000)


class BookUpdateIn(BaseModel):
    isbn: Optional[str] = Field(default=None, min_length=10, max_length=20)
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    author: Optional[str] = Field(default=None, min_length=1, max_length=100)
    publisher: Optional[str] = Field(default=None, max_length=100)
    publish_date: Optional[date] = None
    price: Optional[float] = Field(default=None, gt=0)
    category_id: Optional[int] = None
    total_stock: Optional[int] = Field(default=None, ge=1, le=9999)
    cover_url: Optional[str] = Field(default=None, max_length=500)
    description: Optional[str] = Field(default=None, max_length=2000)


class BookOut(BaseModel):
    id: int
    isbn: str
    name: str
    author: str
    publisher: str
    publish_date: Optional[date] = None
    price: float
    category_id: Optional[int] = None
    category_name: Optional[str] = None
    total_stock: int
    available_stock: int
    cover_url: str
    description: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class BookPageResp(BaseModel):
    list: List[BookOut]
    total: int
    page: int
    page_size: int


# =========================================================
# 借阅模块
# =========================================================
class BorrowCreateIn(BaseModel):
    book_id: int = Field(gt=0)


class BorrowOut(BaseModel):
    id: int
    user_id: int
    username: Optional[str] = None
    book_id: int
    book_name: Optional[str] = None
    isbn: Optional[str] = None
    borrow_date: date
    due_date: date
    return_date: Optional[date] = None
    status: str
    renew_count: int
    fine_amount: float
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class BorrowPageResp(BaseModel):
    list: List[BorrowOut]
    total: int
    page: int
    page_size: int


# =========================================================
# 统计模块
# =========================================================
class TrendItem(BaseModel):
    date: str
    count: int


class DashboardOut(BaseModel):
    total_books: int
    available_books: int
    total_users: int
    active_users: int
    total_categories: int
    active_borrows: int
    overdue_borrows: int
    today_borrows: int
    today_returns: int
    total_fines: float
    borrow_trend: List[TrendItem] = []
    category_distribution: List[dict] = []
    hot_books: List[dict] = []
