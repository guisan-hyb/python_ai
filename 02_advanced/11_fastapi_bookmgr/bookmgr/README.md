# 110_fastapi_bookmgr 后端学习文档

> 项目：FastAPI + SQLAlchemy 2 (async) + MySQL + JWT/RBAC 图书管理系统。
> 运行环境：Python 3.13 + `uv` 独立 `.venv`，MySQL 8.4 库 `bookmgr`，后端 `http://127.0.0.1:8000`，前端 `http://127.0.0.1:5173`。

## 文档目录

| 阶段 | 文档 | 内容 |
|---|---|---|
| 0 | [00-环境搭建与全栈跑通.md](00-环境搭建与全栈跑通.md) | 环境、启动、冒烟验证、项目地图、代理与 CORS 附录 |
| 1 | [01-入口与配置.md](01-入口与配置.md) | `main.py`、`config.py`、`database.py`、lifespan、中间件顺序 |
| 2 | [02-数据模型.md](02-数据模型.md) | `models.py` 四张表与索引、`schemas.py` 校验与序列化 |
| 3 | [03-认证与权限.md](03-认证与权限.md) | bcrypt、JWT、`get_current_user`、RBAC 依赖工厂、刷新令牌 |
| 4 | [04-借书主线.md](04-借书主线.md) | 借书/续借/还书全链路、逾期巡检、库存与并发问题 |
| 5 | [05-异常与中间件.md](05-异常与中间件.md) | 统一异常、RequestID、安全头、CORS、限流、访问日志 |
| 6 | [06-统计与迁移.md](06-统计与迁移.md) | 仪表盘统计、Alembic 迁移、seed、其余业务模块与 RBAC 总表 |
| 工具 | [手敲与只读清单.md](手敲与只读清单.md) | 必手敲 / 半手敲 / 只读文件清单 |

通用 Web 全链路（不限于本项目）：[browser-request-full-chain.md](../../../docs/browser-request-full-chain.md)

## 启动速查

```bash
cd /Users/huoyibo/py/02_advanced/11_fastapi_bookmgr

# 后端
.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000

# 前端（另开终端）
cd frontend && npm run dev -- --host 127.0.0.1
```

测试账号：`admin / admin123456`、`librarian / lib123456`、`reader01 / reader123`。

## 学习方式

1. 按 0 → 6 顺序读，每阶段先看“30 秒速览”，再拆代码、跑实测、做小练习；
2. 必手敲文件见 [手敲与只读清单.md](手敲与只读清单.md)；
3. 所有结论以实测为准，源码注释（如中间件顺序）可能写错。
