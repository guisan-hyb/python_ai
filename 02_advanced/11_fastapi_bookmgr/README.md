# 企业级图书馆管理系统（Library Manager）

基于 **FastAPI + SQLAlchemy(异步) + MySQL** 与 **Vue 3 + Vite + Element Plus** 构建的现代化图书管理系统，
覆盖图书采编、借阅流通、逾期罚款、读者与馆员协同的全流程数字化管理。

---

## ✨ 功能特性

### 后端
| 模块 | 能力 |
|------|------|
| 认证 | 注册、登录（OAuth2 表单）、刷新令牌、修改密码、bcrypt 加盐哈希 |
| 权限 | RBAC 三角色：**admin / librarian / reader**，接口级权限校验 |
| 图书 | 增删改查、ISBN 唯一校验、按书名/作者/ISBN 模糊检索、按分类过滤、分页 |
| 分类 | 分类增删改查（含图书数量统计，分类下有图书时禁止删除） |
| 借阅 | 借书（库存校验、在借上限、逾期拦截）、还书（自动计算逾期罚款）、续借、逾期巡检 |
| 用户 | 用户分页管理、角色分配、禁用/启用、重置密码 |
| 统计 | 仪表盘：馆藏/在借/逾期/用户/今日借还/累计罚款、近 30 天借阅趋势、分类分布、热门图书 |
| 安全 | 请求 ID 全链路追踪、安全响应头、IP 限流（登录接口更严格）、统一异常处理 |
| 性能 | 异步 IO、连接池、COUNT(*) 高效分页、selectinload 关联预加载、组合索引 |

### 前端
- 深蓝商务风 + 金色点缀的高端视觉设计，深色侧边栏 + 渐变统计卡片
- 分屏式登录页、玻璃拟态卡片、路由切换过渡动画
- 仪表盘 ECharts 图表：借阅趋势折线图、分类环形图、热门图书条形图
- 完整页面：登录 / 注册 / 仪表盘 / 图书 / 分类 / 借阅 / 我的借阅 / 用户 / 个人中心
- 基于角色动态渲染菜单与操作按钮（读者只能借书与还自己的书）
- axios 拦截器统一处理令牌注入、业务错误、401 自动跳转登录

---

## 🧱 技术栈

**后端**：FastAPI 0.110+ · SQLAlchemy 2.0 (async) · aiomysql · python-jose · bcrypt · Alembic · Pydantic v2

**前端**：Vue 3 · Vite 5 · Element Plus · Pinia · Vue Router · axios · ECharts

---

## 📁 项目结构

```
110_fastapi_bookmgr/
├── main.py                 # 应用入口（lifespan、中间件、路由装配）
├── config.py               # 全局配置（pydantic-settings 读取 .env）
├── database.py             # 异步引擎 / 连接池 / 会话依赖
├── models.py               # ORM 模型：用户 / 分类 / 图书 / 借阅
├── schemas.py              # Pydantic 请求响应模型
├── security.py             # bcrypt 哈希 + JWT 签发/解析
├── dependencies.py         # get_current_user / require_roles(RBAC)
├── exceptions.py           # 全局异常处理
├── seed.py                 # 种子数据脚本（账号/分类/示例图书）
├── services/               # 业务服务层：auth / book / category / borrow / user / stats
├── routers/                # 路由层：auth / book / category / borrows / users / stats
├── middleware/             # 请求ID / 安全头 / 限流 / 访问日志
├── alembic/                # 数据库迁移脚手架
│   └── versions/0001_initial.py
├── requirements.txt
├── .env                    # 环境变量（数据库/密钥/借阅规则）
└── frontend/               # Vue 3 前端工程
    ├── src/
    │   ├── api/            # axios 封装 + 各业务 API
    │   ├── stores/         # Pinia 用户状态
    │   ├── router/         # 路由 + RBAC 守卫
    │   ├── layouts/        # 主布局
    │   ├── views/          # 页面组件
    │   ├── styles/         # 全局设计系统
    │   └── utils/          # 格式化工具
    ├── vite.config.js      # 开发代理 / 构建配置
    └── package.json
```

---

## 🚀 快速开始

### 0. 环境要求
- Python 3.12（本机推荐使用 conda 环境 **`PYTHON_BASE`**）
- Node.js 18+ / npm
- MySQL 5.7+ / 8.0+

### 1. 数据库准备
在 MySQL 中创建数据库（默认名 `test_db`，字符集 `utf8mb4`），然后修改项目根目录 `.env`：

```ini
DATABASE_URL=mysql+aiomysql://root:密码@主机:端口/test_db?charset=utf8mb4
SECRET_KEY=请替换为足够长的随机字符串
ALLOW_ORIGINS=["http://localhost:5173"]
```

### 2. 后端启动

```bash
# 激活虚拟环境（本机）
conda activate PYTHON_BASE

# 安装依赖
pip install -r requirements.txt

# 初始化种子数据（管理员/馆员/读者账号 + 分类 + 示例图书）
python seed.py

# 启动服务（默认 8000 端口，自动建表）
python main.py
# 或 : uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

启动成功后访问：
- 接口文档：http://127.0.0.1:8000/docs
- 健康检查：http://127.0.0.1:8000/health

> 💡 **离线安装**：若无法访问 PyPI，请提前在可联网机器上下载依赖 wheel 后离线安装。

### 3. 前端启动

```bash
cd frontend

# 安装依赖（沙箱/无网环境请加 --ignore-scripts）
npm install

# 开发模式（默认 5173 端口，/api 自动代理到 http://localhost:8000）
npm run dev

# 生产构建（输出 dist/）
npm run build

# 预览构建产物
npm run preview
```

> 后端不在默认 8000 端口时，可设置环境变量指定代理目标：
> `VITE_API_TARGET=http://127.0.0.1:8001 npm run dev`

访问 http://localhost:5173 进入系统。

---

## 👤 默认账号（种子数据）

| 角色 | 用户名 | 密码 | 说明 |
|------|--------|------|------|
| 管理员 | `admin` | `admin123456` | 全部权限（含用户管理） |
| 馆员 | `librarian` | `lib123456` | 图书/分类/借阅管理 |
| 读者 | `reader01` | `reader123` | 借书、还书、续借、个人中心 |

> 读者也可在登录页注册新账号（默认角色为 reader）。

---

## 🔌 API 概览（统一前缀 `/api`）

| 方法 | 路径 | 说明 | 权限 |
|------|------|------|------|
| POST | `/api/auth/register` | 注册 | 公开 |
| POST | `/api/auth/login` | 登录（表单） | 公开 |
| POST | `/api/auth/refresh` | 刷新令牌 | 公开 |
| GET | `/api/auth/me` | 当前用户 | 登录 |
| POST | `/api/auth/change-password` | 修改密码 | 登录 |
| GET/POST | `/api/books` | 图书列表 / 新增 | 登录 / 管理员·馆员 |
| GET/PUT/DELETE | `/api/books/{id}` | 详情 / 更新 / 删除 | 登录 / 管理员·馆员 |
| GET/POST | `/api/categories` | 分类列表 / 新增 | 登录 / 管理员·馆员 |
| PUT/DELETE | `/api/categories/{id}` | 更新 / 删除 | 管理员·馆员 |
| POST | `/api/borrows` | 借书 | 登录 |
| POST | `/api/borrows/{id}/return` | 还书 | 本人或管理员·馆员 |
| POST | `/api/borrows/{id}/renew` | 续借 | 本人或管理员·馆员 |
| GET | `/api/borrows` | 全部借阅记录 | 管理员·馆员 |
| GET | `/api/borrows/my` | 我的借阅 | 登录 |
| GET/POST/PUT/DELETE | `/api/users` ... | 用户管理 | 管理员 |
| GET | `/api/stats/dashboard` | 仪表盘统计 | 登录 |

**统一响应结构**：`{ "code": 200, "msg": "ok", "data": ... }`（业务错误同样以 200 返回 code，鉴权失败返回 401/403）。

**借阅规则**（`.env` 可调）：借期 30 天 · 同时最多 5 本 · 可续借 1 次（+15 天）· 逾期罚款 ¥0.5/天 · 有逾期未还禁止再借。

---

## 🔐 安全设计

1. **密码**：bcrypt 12 轮加盐哈希（原生 bcrypt 库，兼容 bcrypt ≥ 4.1）
2. **JWT**：HS256，携带 `sub / role / iat / jti / exp`，访问令牌 60 分钟、刷新令牌 7 天
3. **RBAC**：`require_roles` 依赖在接口层强制校验角色
4. **限流**：内存滑动窗口，按 IP+路径计数；登录/注册接口每秒 10 次上限
5. **安全头**：`X-Content-Type-Options / X-Frame-Options / X-XSS-Protection` 等
6. **全链路追踪**：`X-Request-ID` 响应头 + 访问日志（方法/路径/状态/耗时/IP）
7. **异常处理**：参数校验错误返回具体字段提示；生产环境隐藏内部异常细节
8. **输入校验**：Pydantic 全字段约束（长度/范围/正则/邮箱）

> ⚠️ 生产环境请务必：更换 `SECRET_KEY`、配置 HTTPS、在 `.env` 中收紧 `ALLOW_ORIGINS`、多实例部署时把限流替换为 Redis 方案。

---

## 🗄️ 数据库迁移（Alembic，生产标准）

开发环境启动时自动建表；生产环境推荐使用迁移管理：

```bash
# 首次：对空库执行迁移
alembic upgrade head

# 已有库（曾用 create_all 建表）：标记当前版本
alembic stamp head

# 模型变更后：生成新迁移
alembic revision --autogenerate -m "描述"
alembic upgrade head
```

---

## 🏭 生产部署建议

```bash
# 后端（多 worker）
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4

# 或 gunicorn + uvicorn worker
gunicorn main:app -k uvicorn.workers.UvicornWorker -w 4 -b 0.0.0.0:8000

# 前端构建
cd frontend && npm run build

# Nginx 反向代理示例
# location /api/ { proxy_pass http://127.0.0.1:8000; }
# location /     { root /path/to/frontend/dist; try_files $uri $uri/ /index.html; }
```

---

## ❓常见问题

| 问题 | 解决 |
|------|------|
| `bcrypt` 与 `passlib` 报错 | 本项目直接使用 bcrypt 库，无需 passlib |
| 端口 8000 被占用 | 更换端口并设置前端 `VITE_API_TARGET`，或结束占用进程 |
| 前端 npm install 失败（沙箱） | 使用 `npm install --ignore-scripts` |
| 接口 401 | 令牌过期，前端自动跳转登录；或重新登录 |
| 接口 429 | 触发限流，稍候重试 |
| 数据库连接失败 | 检查 `.env` 的 `DATABASE_URL` 与 MySQL 服务 |

---

## 📄 License

仅供学习与内部使用。
