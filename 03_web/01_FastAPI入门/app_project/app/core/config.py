"""集中配置：全部可以通过 FASTAPI_DEMO_ 前缀的环境变量覆盖。"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "project_demo.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="FASTAPI_DEMO_",
        env_file=".env",
        extra="ignore",
    )

    app_name: str = "FastAPI 分层示例"
    debug: bool = False
    database_url: str = f"sqlite:///{DEFAULT_DB_PATH}"
    secret_key: str = "dev-only-change-me-please-use-32-bytes-min"
    access_token_expire_minutes: int = 30


@lru_cache
def get_settings() -> Settings:
    return Settings()
