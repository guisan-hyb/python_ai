"""
全局配置中心
使用 pydantic-settings 从 .env 读取，所有配置集中管理，符合企业开发规范。
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    # ========== 应用基础 ==========
    APP_NAME: str = "企业级图书馆管理系统"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False
    API_PREFIX: str = "/api"

    # ========== JWT 认证 ==========
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60          # 访问令牌有效期
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7             # 刷新令牌有效期

    # ========== 数据库 ==========
    DATABASE_URL: str

    # ========== CORS ==========
    ALLOW_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # ========== 安全 / 限流 ==========
    RATE_LIMIT_PER_MINUTE: int = 120               # 普通接口每分钟请求上限
    LOGIN_RATE_LIMIT_PER_MINUTE: int = 10          # 登录/注册接口每分钟上限(防爆破)

    # ========== 借阅业务规则 ==========
    MAX_BORROW_DAYS: int = 30                      # 单次借阅最长天数
    MAX_BORROW_COUNT: int = 5                      # 单用户同时最大在借数量
    MAX_RENEW_COUNT: int = 1                       # 最多续借次数
    RENEW_DAYS: int = 15                           # 每次续借增加的天数
    FINE_PER_DAY: float = 0.5                      # 逾期每日罚款(元)

    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", case_sensitive=True
    )


settings = Settings()
