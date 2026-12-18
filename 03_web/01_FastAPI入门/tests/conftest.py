"""pytest 公共配置：把示例目录加入 import 路径，并隔离测试数据库。"""

import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / "app_project"))

os.environ["FASTAPI_DEMO_DATABASE_URL"] = "sqlite://"
os.environ["FASTAPI_DEMO_SECRET_KEY"] = "test-secret-key-must-be-at-least-32-bytes"
