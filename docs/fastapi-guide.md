# FastAPI 后端开发全景入门（0 基础）

> 环境：Python 3.13.18、FastAPI 0.168.0、Starlette 1.10.0、Pydantic 2.14.4、SQLAlchemy 2.1.10、Uvicorn 0.57.0、pytest 9.2.0，核对日期 2026-12-17。
> 配套代码：[03_web/01_FastAPI入门](../03_web/01_FastAPI入门)。文中所有命令输出均在本机实测，16 个 pytest 用例全部通过。
> 小步练习：[exercises](../03_web/01_FastAPI入门/exercises)。觉得文档跨度大时，先按 01~10 逐个做完再回看正文。
> 依赖：`fastapi[standard]`、`sqlalchemy`、`alembic`、`pyjwt`、`pwdlib[argon2]`、`pytest`（dev）。

## 30 秒速览

- **分工**：FastAPI 负责路由、校验、依赖注入和文档；Uvicorn 负责监听端口、收发 HTTP。
- **一个接口** = 装饰器 + 函数 + 类型标注；路径、查询、JSON 请求体由 FastAPI 自动解析。
- **数据契约**：请求体和响应体用 Pydantic 模型；`response_model` 决定对外暴露哪些字段。
- **数据库**：SQLAlchemy 管模型与查询，每个请求一个 `Session`；生产用 Alembic 迁移。
- **鉴权**：表单登录 → 签发 JWT → 请求头 `Bearer` → 依赖注入当前用户。
- **测试与部署**：TestClient + 依赖替换写测试；生产用 `uvicorn --workers` 或容器。

## 目录

1. [先建立一张地图](#1-先建立一张地图)
2. [HTTP 最小必要知识](#2-http-最小必要知识)
3. [安装、目录与运行方式](#3-安装目录与运行方式)
4. [第一个应用：路由与自动文档](#4-第一个应用路由与自动文档)
5. [路径参数、查询参数与校验](#5-路径参数查询参数与校验)
6. [Pydantic 模型：请求体与响应体](#6-pydantic-模型请求体与响应体)
7. [依赖注入](#7-依赖注入)
8. [错误处理](#8-错误处理)
9. [同步与异步](#9-同步与异步)
10. [响应进阶：模板、上传、流式、WebSocket、中间件](#10-响应进阶模板上传流式websocket中间件)
11. [数据库：SQLAlchemy 接入](#11-数据库sqlalchemy-接入)
12. [分层项目：配置、JWT 鉴权与业务分层](#12-分层项目配置jwt-鉴权与业务分层)
13. [接口测试](#13-接口测试)
14. [数据库迁移：Alembic](#14-数据库迁移alembic)
15. [工程化检查清单](#15-工程化检查清单)
16. [部署](#16-部署)
17. [常见坑清单](#17-常见坑清单)
18. [学习路线与命令速查](#18-学习路线与命令速查)
19. [本机验证记录](#19-本机验证记录)

## 1. 先建立一张地图

FastAPI 不是一个“什么都管”的框架，它把 Web 层交给 Starlette，把数据校验交给 Pydantic，自己负责把两者粘起来并生成 OpenAPI 文档。

```text
浏览器 / curl / 前端 / 手机 App
            │  HTTP(S) 请求
            ▼
┌───────────────────────────────┐
│ Uvicorn（ASGI 服务器）         │  监听端口、解析 HTTP、管理进程
└───────────────────────────────┘
            │  ASGI 调用（async）
            ▼
┌───────────────────────────────┐
│ FastAPI 应用                   │
│  ├─ Starlette：路由/中间件/WS  │
│  ├─ Pydantic：校验/序列化      │
│  └─ OpenAPI：/docs 文档        │
└───────────────────────────────┘
            │
            ▼
      业务代码 / 数据库 / Redis / 外部服务
```

用餐厅打比方：

- **Uvicorn** 是门口接待和传菜员，负责把外面的请求送进来、把做好的菜端出去。
- **FastAPI** 是前台，按菜单（路由）把请求分给对应的厨师（路由函数）。
- **Pydantic** 是验单员，检查顾客点的菜是否合法、数量是否超限。
- **路由函数** 是厨师，真正做业务。
- **OpenAPI** 是自动生成的菜单，告诉别人这家店有哪些接口、参数怎么传。

几个容易混淆的点：

| 名字 | 是什么 | 在示例中的位置 |
| --- | --- | --- |
| FastAPI | Web 框架，提供装饰器、依赖注入、异常处理 | `app = FastAPI()` |
| Starlette | 底层 ASGI 框架，FastAPI 的底座 | 由 FastAPI 间接使用 |
| Pydantic | 数据模型与校验库 | `class ItemIn(BaseModel)` |
| Uvicorn | ASGI 服务器，真正监听 8000 端口 | `uvicorn app.main:app` |
| ASGI | 异步 Web 服务器与应用之间的协议 | 不需要手写 |

记住一句话：**FastAPI 代码本身不监听端口，监听端口的是 Uvicorn。**

## 2. HTTP 最小必要知识

### 2.1 一次请求长什么样

```http
POST /items?debug=1 HTTP/1.1
Host: 127.0.0.1:8000
Content-Type: application/json
Authorization: Bearer eyJhbGciOi...

{"name": "机械键盘", "price_cents": 19900}
```

拆开看：

- **方法**：`POST`
- **路径**：`/items`
- **查询串**：`debug=1`
- **请求头**：`Host`、`Content-Type`、`Authorization`
- **请求体**：JSON 字符串

响应也由三部分组成：

```http
HTTP/1.1 201 Created
Content-Type: application/json
Location: /items/1

{"id": 1, "name": "机械键盘", "price_cents": 19900}
```

### 2.2 方法：动词决定语义

| 方法 | 语义 | 幂等 | 典型用途 |
| --- | --- | --- | --- |
| `GET` | 读取 | 是 | 查列表、查详情 |
| `POST` | 新建 / 触发动作 | 否 | 创建订单、登录 |
| `PUT` | 整体替换 | 是 | 覆盖整条记录 |
| `PATCH` | 部分更新 | 通常否 | 只改价格 |
| `DELETE` | 删除 | 是 | 删除商品 |
| `HEAD` | 只要响应头 | 是 | 探活、检查资源 |
| `OPTIONS` | 询问支持的能力 | 是 | CORS 预检 |

“幂等”指同一个请求重复执行多次，服务端最终状态一致。`POST /orders` 重复调用可能创建两笔订单，所以不幂等。

### 2.3 状态码：先记常用的

| 状态码 | 含义 | 什么时候用 |
| --- | --- | --- |
| `200 OK` | 成功 | 查询、更新成功 |
| `201 Created` | 已创建 | `POST` 新建资源 |
| `204 No Content` | 成功但无响应体 | `DELETE` 成功 |
| `307 Temporary Redirect` | 临时重定向 | 路径补斜杠 |
| `400 Bad Request` | 请求格式错误 | 手写的业务校验失败 |
| `401 Unauthorized` | 未认证 | 没带 token / token 失效 |
| `403 Forbidden` | 已认证但无权限 | 登录了，但不能改别人的商品 |
| `404 Not Found` | 资源或路由不存在 | 商品 ID 不存在 |
| `405 Method Not Allowed` | 方法不支持 | 对只读接口发 `DELETE` |
| `409 Conflict` | 冲突 | 用户名已存在 |
| `422 Unprocessable Entity` | 参数校验失败 | FastAPI/Pydantic 默认 |
| `429 Too Many Requests` | 限流 | 请求太频繁 |
| `500 Internal Server Error` | 服务端异常 | 未捕获的代码错误 |
| `502/503` | 上游错误 / 服务不可用 | 网关、过载、维护 |

重点区分：

- `401` 是“你是谁我不知道”，通常要重新登录。
- `403` 是“我知道你是谁，但你不能做这件事”。
- FastAPI 的参数校验失败默认返回 **422**，不是 400。很多前端同学会在这里对不上。

### 2.4 参数放在哪里

| 位置 | 示例 | FastAPI 写法 |
| --- | --- | --- |
| 路径 | `/items/42` | `item_id: int` + `Path(...)` |
| 查询串 | `/items?limit=10` | `limit: int = 10` + `Query(...)` |
| 请求体 | `{"name": "键盘"}` | Pydantic 模型参数 |
| 请求头 | `X-Token: secret` | `Header(...)` |
| Cookie | `session=abc` | `Cookie(...)` |
| 表单 | `username=demo&password=...` | `Form(...)` / `OAuth2PasswordRequestForm` |
| 文件 | `multipart/form-data` | `UploadFile` + `File(...)` |

### 2.5 JSON 与 Content-Type

请求体是 JSON 时，必须带：

```http
Content-Type: application/json
```

如果登录接口要的是表单，却发了 JSON，FastAPI 会返回 422。反过来，创建商品的 JSON 接口如果发表单，也会解析失败。**先看接口定义要什么格式，再决定怎么发。**

### 2.6 REST 与 CRUD 的常见映射

| 业务动作 | 方法与路径 |
| --- | --- |
| 列表 | `GET /items` |
| 详情 | `GET /items/{id}` |
| 新建 | `POST /items` |
| 部分更新 | `PATCH /items/{id}` |
| 删除 | `DELETE /items/{id}` |

这不是法律，但遵循它能让别人一眼看懂接口。

### 2.7 无状态

HTTP 本身不保存“上一次请求是谁”。所以登录后要把凭证（通常是 token）放在每次请求头里。服务端不能假设“这个浏览器刚刚登录过”。

## 3. 安装、目录与运行方式

### 3.1 安装了什么

仓库根目录执行过：

```bash
uv add "fastapi[standard]"
uv add sqlalchemy alembic pyjwt "pwdlib[argon2]"
uv add --dev pytest
```

`fastapi[standard]` 不只是 FastAPI 本体，还带了常用的周边：

| 包 | 用途 |
| --- | --- |
| `fastapi` | 框架本体 |
| `starlette` | 底层 ASGI 框架 |
| `pydantic` | 数据校验与序列化 |
| `uvicorn[standard]` | 开发/生产都能用的 ASGI 服务器 |
| `httpx` | 测试客户端与 HTTP 调用 |
| `jinja2` | HTML 模板 |
| `python-multipart` | 表单、文件上传 |
| `email-validator` | `EmailStr` 校验 |
| `fastapi-cli` | `fastapi dev` / `fastapi run` 命令 |
| `pydantic-settings` | 环境变量配置 |

它还会带上 FastAPI CLI、Cloud CLI、OpenTelemetry、Sentry 等依赖，所以第一次安装新增了 27 个包。学习阶段图省事可以接受；想精简就改成 `fastapi uvicorn[standard]`。

### 3.2 目录约定

```text
py/
├─ pyproject.toml            # uv workspace 根配置
├─ uv.lock                   # 全仓库共享锁文件
├─ .venv/                    # 全仓库共享虚拟环境
└─ 03_web/01_FastAPI入门/
   ├─ 01_hello.py            # 最小应用
   ├─ 02_params.py           # 参数
   ├─ 03_pydantic.py         # 模型
   ├─ 04_dependencies.py     # 依赖注入
   ├─ 05_errors.py           # 错误处理
   ├─ 06_async.py            # 异步
   ├─ 07_responses.py        # 模板/上传/流式/WS/中间件
   ├─ app_db/                # SQLAlchemy 数据库示例
   ├─ app_project/           # 分层项目 + JWT + Alembic + Dockerfile
   ├─ templates/             # Jinja2 模板
   ├─ static/                # 静态文件
   └─ tests/                 # pytest + TestClient
```

根目录是 uv workspace，`py-learn/` 是其中一个成员。日常在根目录用 `uv run`，不需要手动激活 `.venv`。另一台机器拉代码后执行一次：

```bash
uv sync --all-packages
```

### 3.3 三种启动方式

**方式一：单文件，最简单**

```bash
uv run fastapi dev "03_web/01_FastAPI入门/01_hello.py"
```

**方式二：带包内导入的示例，先进入所在目录**

```bash
cd "03_web/01_FastAPI入门"
uv run fastapi dev app_db/main.py
```

**方式三：生产式启动**

```bash
cd "03_web/01_FastAPI入门/app_project"
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

为什么方式二要先 `cd`：`app_db/main.py` 里写的是 `from app_db import crud`，Python 需要能找到 `app_db` 这个包的父目录。`fastapi dev` 会把当前工作目录参与导入路径，所以进入 `03_web/01_FastAPI入门` 再启动最稳。

`fastapi dev` 自带热重载：改代码后自动重启。生产不要用 `dev`，用 `uvicorn`（见第 16 节）。

### 3.4 打开文档

启动后访问：

- `http://127.0.0.1:8000/docs`：Swagger UI，可以直接点 “Try it out” 发请求。
- `http://127.0.0.1:8000/openapi.json`：机器可读的接口契约。

实测 `GET /docs` 返回 200。

## 4. 第一个应用：路由与自动文档

文件：[01_hello.py](../03_web/01_FastAPI入门/01_hello.py)

```python
from fastapi import FastAPI

app = FastAPI(title="Hello FastAPI", version="0.1.0")


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": "Hello, FastAPI!"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

逐行理解：

1. `FastAPI()` 创建应用对象，`title` 和 `version` 会出现在 `/docs` 和 `openapi.json` 里。
2. `@app.get("/")` 是装饰器：把下面的函数注册成“收到 `GET /` 时调用”。
3. 函数返回 `dict`，FastAPI 自动转成 JSON，并设置 `Content-Type: application/json`。
4. 返回类型 `dict[str, str]` 不参与路由匹配，但能让编辑器提示更好，也能生成更准确的文档。
5. 普通 `def` 路由会被放进线程池执行，不阻塞事件循环（第 9 节展开）。

实测：

```text
GET /            -> {"message": "Hello, FastAPI!"}
GET /health      -> {"status": "ok"}
GET /hello/张三   -> {"message": "Hello, 张三!"}
GET /docs        -> 200
openapi title    -> Hello FastAPI
```

一个最小应用只需要 3 行核心代码：导入、创建 `app`、注册路由。剩下的都是可选的工程能力。

## 5. 路径参数、查询参数与校验

文件：[02_params.py](../03_web/01_FastAPI入门/02_params.py)

### 5.1 路径参数

```python
@app.get("/items/{item_id}")
def get_item(
    item_id: Annotated[int, Path(ge=1, description="商品 ID，必须大于等于 1")],
) -> dict[str, object]:
    return {"item_id": item_id}
```

- `{item_id}` 是占位符。
- 类型标注 `int` 让 FastAPI 自动把字符串 `"5"` 转成整数 `5`。
- 转换失败或 `ge=1` 不满足时，返回 422，不会进入函数体。

实测 `GET /items/0`：

```json
{
  "detail": [
    {
      "type": "greater_than_equal",
      "loc": ["path", "item_id"],
      "msg": "Input should be greater than or equal to 1",
      "input": "0",
      "ctx": {"ge": 1}
    }
  ]
}
```

注意 `input` 是字符串 `"0"`：这是从 URL 里取到的原始文本，校验器还没来得及转成整数。

### 5.2 查询参数

```python
@app.get("/items/")
def list_items(
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
    item_type: ItemType | None = None,
    tags: Annotated[list[str] | None, Query()] = None,
) -> dict[str, object]:
    ...
```

- 不是路径占位符的简单类型参数，默认按查询参数解析。
- `= 0` 表示可选，不传就用默认值。
- `Query(ge=0)`、`Query(le=50)` 做范围校验。
- `item_type: ItemType | None` 只接受枚举里的值。
- `list[str]` 支持重复传参：`?tags=a&tags=b`。

实测：

```text
GET /items/?skip=5&limit=10&item_type=book&tags=a&tags=b
-> {"skip": 5, "limit": 10, "item_type": "book", "tags": ["a", "b"]}

GET /items/?limit=100  -> 422
GET /items/?item_type=unknown -> 422
```

### 5.3 枚举参数

```python
from enum import StrEnum

class ItemType(StrEnum):
    book = "book"
    electronics = "electronics"
    food = "food"
```

Python 3.11+ 推荐 `StrEnum`。它同时是字符串和枚举，JSON 序列化自然。旧写法 `class ItemType(str, Enum)` 也能用，但 ruff 会提示换成 `StrEnum`。

### 5.4 通配路径

```python
@app.get("/files/{file_path:path}")
def read_file(file_path: str) -> dict[str, str]:
    return {"file_path": file_path}
```

`:path` 允许参数里带 `/`，所以 `/files/a/b/c.txt` 会得到 `a/b/c.txt`。

### 5.5 路由顺序的坑

FastAPI 按注册顺序匹配。如果有：

```python
@app.get("/items/{item_id}")
def get_item(item_id: int): ...

@app.get("/items/latest")
def latest(): ...
```

请求 `/items/latest` 会先命中 `/items/{item_id}`，然后因为 `"latest"` 转不成整数而返回 422。**固定路径要放在动态路径前面。**

### 5.6 参数来源速查

| 你想取 | 写法 |
| --- | --- |
| 路径 | `item_id: int` 或 `Path(...)` |
| 查询 | 普通参数 + `Query(...)` |
| JSON 请求体 | Pydantic 模型参数 |
| 单个表单字段 | `Form(...)` |
| 文件 | `UploadFile` + `File(...)` |
| 请求头 | `Header(...)` |
| Cookie | `Cookie(...)` |

布尔查询参数会自动识别 `true/1/yes/on` 和 `false/0/no/off`。

## 6. Pydantic 模型：请求体与响应体

文件：[03_pydantic.py](../03_web/01_FastAPI入门/03_pydantic.py)

### 6.1 请求体模型

```python
class ItemIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=50)
    price_cents: int = Field(gt=0, description="价格，单位：分")
    tags: list[str] = Field(default_factory=list, max_length=5)
    address: Address | None = None
```

- 路由参数写成 `item: ItemIn`，FastAPI 就知道要从 JSON 请求体里解析。
- `BaseModel` 自动做类型转换与校验。
- `Field(...)` 管长度、范围、默认值、文档描述。
- `extra="forbid"` 表示多传未知字段直接 422；默认是 `ignore`，会悄悄丢掉未知字段。

实测多传字段：

```json
{
  "detail": [
    {
      "type": "extra_forbidden",
      "loc": ["body", "unknown"],
      "msg": "Extra inputs are not permitted",
      "input": 1
    }
  ]
}
```

### 6.2 自定义校验

```python
@field_validator("name")
@classmethod
def name_must_not_be_blank(cls, value: str) -> str:
    if not value.strip():
        raise ValueError("name 不能全是空白字符")
    return value.strip()
```

`min_length=1` 拦不住 `"   "`，所以再补一个业务校验。实测返回 422，错误信息里带 `Value error, name 不能全是空白字符`。

### 6.3 响应模型

```python
class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price_cents: int
    tags: list[str]
```

路由上写：

```python
@app.post("/items", response_model=ItemOut, status_code=201)
def create_item(item: ItemIn, response: Response) -> ItemOut:
    ...
```

`response_model` 有三个作用：

1. **过滤字段**：数据库模型里有 `password_hash`，响应模型里没有，就不会泄露。
2. **生成文档**：`/docs` 里会显示响应结构。
3. **二次校验**：返回值不符合模型时直接报错，避免脏数据流出去。

`from_attributes=True` 让 Pydantic 能从 ORM 对象的属性读值（Pydantic v1 的 `orm_mode` 已废弃）。

### 6.4 创建成功返回 201

```python
@app.post("/items", response_model=ItemOut, status_code=status.HTTP_201_CREATED)
def create_item(item: ItemIn, response: Response) -> ItemOut:
    ...
    response.headers["Location"] = f"/items/{next_id}"
```

实测响应头里有 `Location: /items/1`，这是 REST 的常见约定：告诉客户端新资源在哪里。

### 6.5 部分更新与 `exclude_unset`

```python
class ItemUpdate(BaseModel):
    name: str | None = None
    price_cents: int | None = None


data = patch.model_dump(exclude_unset=True)
updated = stored.model_copy(update=data)
```

`exclude_unset=True` 只导出客户端真正传了的字段：

- 只传 `{"price_cents": 18800}` → 只改价格，名称保留。
- 显式传 `{"price_cents": null}` → 会导出 `price_cents=None`，尝试把价格设为空。

如果业务上不允许把字段置空，可以再加 `exclude_none=True`，或者在 service 层做校验。

### 6.6 金额为什么用“分”

```python
price_cents: int = Field(gt=0)
```

浮点数 `0.1 + 0.2` 在二进制里不等于 `0.3`，金额用 `float` 会积累误差。常见做法：

- 存整数分（本例）。
- 用 `Decimal` + 数据库 `NUMERIC(10, 2)`。
- 用专门的钱对象/库。

学习阶段先记住：**钱不要用 float。**

### 6.7 Pydantic v1 与 v2 的差异

网上很多教程还是 v1 写法，遇到报错先看版本：

| v1 | v2（当前） |
| --- | --- |
| `@validator` | `@field_validator` |
| `class Config: orm_mode = True` | `model_config = ConfigDict(from_attributes=True)` |
| `.dict()` | `.model_dump()` |
| `.json()` | `.model_dump_json()` |
| `parse_obj()` | `model_validate()` |

FastAPI 0.168 使用 Pydantic 2.x，示例全部按 v2 写。

## 7. 依赖注入

文件：[04_dependencies.py](../03_web/01_FastAPI入门/04_dependencies.py)

### 7.1 为什么需要依赖注入

很多路由都要做同样的事：取数据库会话、校验 token、取当前用户、解析分页参数。如果每个函数都复制一遍，代码会散、测试也难替换。

依赖注入把“准备这些东西”抽成函数，路由只声明“我需要什么”，由 FastAPI 负责调用和传递。

```text
请求
 ├─ get_db()            生成数据库会话，请求结束后关闭
 ├─ get_token()         读 X-Token 请求头
 │   └─ get_current_user() 依赖 token，查当前用户
 └─ 路由函数            拿到上面准备好的对象
```

### 7.2 函数依赖与子依赖

```python
def get_token(x_token: Annotated[str | None, Header()] = None) -> str:
    if x_token != "secret":
        raise HTTPException(status_code=401, detail="缺少或错误的 X-Token")
    return x_token


def get_current_user(token: Annotated[str, Depends(get_token)]) -> dict[str, str]:
    return {"name": "huoyibo", "token": token}


@app.get("/me")
def me(user: Annotated[dict[str, str], Depends(get_current_user)]) -> dict[str, str]:
    return user
```

`get_current_user` 依赖 `get_token`，`/me` 又依赖 `get_current_user`。FastAPI 会自动按依赖链执行，不需要手动调用。

### 7.3 类依赖

```python
class Pagination:
    def __init__(self, skip: int = 0, limit: int = 10):
        self.skip = skip
        self.limit = limit


@app.get("/users")
def list_users(page: Annotated[Pagination, Depends()]):
    return {"skip": page.skip, "limit": page.limit}
```

`Depends()` 不传参数时，FastAPI 会检查类的 `__init__` 签名，把 `skip`、`limit` 当查询参数解析。

### 7.4 `yield` 依赖与资源清理

```python
def get_db():
    db = DbSession()
    try:
        yield db
    finally:
        db.close()
```

`yield` 之前是准备，`yield` 之后是清理。FastAPI 会在响应完成后执行 `finally`，所以数据库会话能可靠关闭。

### 7.5 请求级缓存

```python
@app.get("/shared")
def shared(
    first: Annotated[DbSession, Depends(get_db)],
    second: Annotated[DbSession, Depends(get_db)],
):
    return {"same_instance": first is second}
```

实测返回 `{"same_instance": true}`。同一个请求里，同一个依赖默认只执行一次，结果被复用。如果不希望复用，可以传 `Depends(get_db, use_cache=False)`。

注意：缓存只在**单次请求**内有效，不是全局单例。

### 7.6 路由级依赖

```python
admin_router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(get_token)],
)
```

挂在 router 上的依赖对该 router 下所有路由生效，适合统一鉴权。实测 `/admin/stats` 不带 `X-Token` 返回 401，带上后返回 200。

### 7.7 测试里替换依赖

```python
module.app.dependency_overrides[module.get_current_user] = lambda: {"name": "mock"}
try:
    assert client.get("/me").json() == {"name": "mock"}
finally:
    module.app.dependency_overrides.clear()
```

这是 FastAPI 测试最常用的技巧：不用真的登录，就能把“当前用户”替换成测试数据。用完记得清理，避免污染其他用例。

### 7.8 常见依赖

| 依赖 | 作用 |
| --- | --- |
| `get_db` | 提供请求级数据库会话 |
| `get_current_user` | 解析 token、返回用户 |
| `Pagination` | 统一分页参数 |
| `get_settings` | 读取配置 |
| `require_role("admin")` | 角色权限校验 |

## 8. 错误处理

文件：[05_errors.py](../03_web/01_FastAPI入门/05_errors.py)

### 8.1 直接抛 `HTTPException`

```python
@app.get("/items/{item_id}")
def get_item(item_id: int) -> dict[str, int]:
    if item_id >= 100:
        raise ItemNotFound(item_id)
    return {"item_id": item_id}
```

最简单的业务错误：

```python
from fastapi import HTTPException

raise HTTPException(status_code=404, detail=f"商品 {item_id} 不存在")
```

默认响应体是 `{"detail": "商品 99 不存在"}`。

### 8.2 自定义异常 + 统一处理器

```python
class ItemNotFound(Exception):
    def __init__(self, item_id: int) -> None:
        self.item_id = item_id


@app.exception_handler(ItemNotFound)
async def item_not_found_handler(request: Request, exc: ItemNotFound) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={"error": "item_not_found", "item_id": exc.item_id},
    )
```

实测：

```text
GET /items/999 -> 404 {"error": "item_not_found", "item_id": 999}
```

业务层可以只抛 `ItemNotFound`，不用知道 HTTP 状态码；HTTP 层统一把它翻译成响应。分层项目里这叫“领域异常到 HTTP 的映射”。

### 8.3 统一校验错误格式

```python
@app.exception_handler(RequestValidationError)
async def validation_error_handler(request, exc):
    detail = [
        {"field": ".".join(str(part) for part in error["loc"]), "message": error["msg"]}
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={"error": "invalid_request", "detail": detail},
    )
```

实测 `GET /items/0`：

```json
{
  "error": "invalid_request",
  "detail": [
    {
      "field": "path.item_id",
      "message": "Input should be greater than or equal to 1"
    }
  ]
}
```

为什么要自己转一遍：Pydantic 原始 `errors()` 里可能带 `ctx`、异常对象等不适合直接 JSON 化的内容。只挑 `loc` 和 `msg` 更稳定。

如果公司规范要求参数错误返回 400，也可以在这里改成 400；关键是**全项目统一**。

### 8.4 未捕获异常

示例里的 `/boom` 故意抛 `RuntimeError`。没有注册处理器时：

- 生产环境：Uvicorn 返回 500，并在服务端日志里打印堆栈。
- `TestClient`：默认会把异常重新抛出，测试里要看到 500 响应，需要 `TestClient(app, raise_server_exceptions=False)`。

原则：

- 客户端只看到“Internal Server Error”之类的通用信息。
- 堆栈、SQL、内部路径只进服务端日志。
- 用请求 ID 把客户端错误和服务端日志串起来。

### 8.5 错误响应设计建议

一个可维护的错误体通常包含：

```json
{
  "error": "item_not_found",
  "message": "商品 99 不存在",
  "request_id": "8f3c...",
  "detail": []
}
```

- `error` 给程序判断，稳定不变。
- `message` 给人看，可以本地化。
- `detail` 放字段级错误。
- `request_id` 方便查日志。

不要把所有错误都塞成 200，也不要把数据库异常原样返回给用户。

## 9. 同步与异步

文件：[06_async.py](../03_web/01_FastAPI入门/06_async.py)

### 9.1 两种路由函数

```python
@app.get("/async")
async def async_route():
    await asyncio.sleep(0.01)
    return {"mode": "async"}


@app.get("/sync")
def sync_route():
    time.sleep(0.01)
    return {"mode": "sync-in-threadpool"}
```

| 写法 | 运行位置 | 适合 |
| --- | --- | --- |
| `async def` + `await` | 事件循环 | 异步 HTTP 客户端、异步数据库、WebSocket |
| 普通 `def` | 线程池 | 同步数据库驱动、同步 SDK、阻塞 IO |

FastAPI 看到普通 `def` 会自动放进线程池，所以同步代码不会直接卡住事件循环。这是很多人不知道但非常重要的细节。

### 9.2 `async def` 里绝对不能写阻塞代码

反例：

```python
@app.get("/blocking-bad")
async def blocking_bad():
    time.sleep(1)          # 卡住整个事件循环 1 秒
    return {"ok": True}
```

`time.sleep` 不会让出控制权。一个请求卡住，所有并发请求都排队。示例里换成了 CPU 密集循环，同样会阻塞：

```python
total = sum(index * index for index in range(200_000))
```

### 9.3 必须调用阻塞库时

```python
from fastapi.concurrency import run_in_threadpool

@app.get("/threadpool")
async def threadpool_route():
    result = await run_in_threadpool(blocking_io)
    return {"mode": "run_in_threadpool", "result": result}
```

`run_in_threadpool` 把阻塞函数丢进线程池，事件循环可以继续处理其他请求。

### 9.4 怎么选

| 场景 | 建议 |
| --- | --- |
| 用 `httpx.AsyncClient` 调外部 HTTP | `async def` + `await` |
| 用 `pymysql` / 同步 SQLAlchemy | 普通 `def`，让 FastAPI 丢线程池 |
| 用 `asyncpg` / `aiomysql` / SQLAlchemy Async | `async def` + `await` |
| 大量 CPU 计算（图像、加密、压缩） | 不要放请求线程；用进程池、任务队列或专门服务 |
| 文件大 IO | 异步库或线程池，别直接 `open().read()` 卡事件循环 |

线程池不是无限的，默认几十个工作线程。所有请求都卡在同步 IO 上时，线程池也会耗尽，所以高并发服务最终还是要用异步驱动或加机器。

### 9.5 一个实用判断

先问自己：**这行代码会不会等？**

- 等网络、等磁盘、等数据库 → 有 IO。
- 如果库支持 `await`，用 `async def`。
- 如果库只有同步 API，用普通 `def`，不要硬写 `async def`。

再看：**这行代码会不会长时间占 CPU？**

- 会 → 不要放在 Web 请求进程里，交给任务队列或独立服务。

## 10. 响应进阶：模板、上传、流式、WebSocket、中间件

文件：[07_responses.py](../03_web/01_FastAPI入门/07_responses.py)

### 10.1 返回什么由你决定

默认返回 `dict`/`list` 会转 JSON；需要其他类型时用响应类：

| 响应类 | 用途 |
| --- | --- |
| `JSONResponse` | 自定义 JSON 与状态码 |
| `HTMLResponse` | 直接返回 HTML |
| `PlainTextResponse` | 纯文本 |
| `RedirectResponse` | 重定向 |
| `StreamingResponse` | 流式输出、SSE、大文件 |
| `FileResponse` | 返回磁盘文件 |
| `Response` | 空响应，如 204 |

### 10.2 Jinja2 模板

```python
BASE_DIR = Path(__file__).parent
templates = Jinja2Templates(directory=BASE_DIR / "templates")


@app.get("/page", response_class=HTMLResponse)
def page(request: Request) -> HTMLResponse:
    context = {"title": "FastAPI 模板页", "items": ["路由", "参数", "Pydantic 模型"]}
    return templates.TemplateResponse(request, "index.html", context)
```

模板文件：[templates/index.html](../03_web/01_FastAPI入门/templates/index.html)。Starlette 1.x 的 `TemplateResponse` 第一个参数是 `request`，老教程里 `TemplateResponse("index.html", {"request": request})` 的写法已经过时。

实测 `GET /page` 返回 200，HTML 里包含“FastAPI 模板页”和“Pydantic 模型”。

### 10.3 静态文件

```python
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
```

模板里直接引用：

```html
<link rel="stylesheet" href="/static/style.css" />
```

实测 `GET /static/style.css` 返回 200。生产环境更推荐把静态文件交给 Nginx/CDN，Python 进程只处理 API。

### 10.4 文件上传

```python
@app.post("/upload")
async def upload(
    file: Annotated[UploadFile, File()],
    note: Annotated[str, Form()] = "",
):
    content = await file.read()
    return {
        "filename": file.filename,
        "content_type": file.content_type,
        "size": len(content),
        "note": note,
    }
```

实测上传 `note.txt`（内容 `hello`）返回：

```json
{"filename": "note.txt", "content_type": "text/plain", "size": 5, "note": "学习上传"}
```

文件上传依赖 `python-multipart`，`fastapi[standard]` 已经带了。大文件不要一次性 `read()` 进内存，应该分块写入磁盘或对象存储。

### 10.5 流式响应与 SSE

```python
@app.get("/stream")
def stream() -> StreamingResponse:
    def events():
        for index in range(3):
            yield f"data: chunk-{index}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")
```

实测响应体包含 `data: chunk-0`、`data: chunk-1`、`data: chunk-2`。SSE 适合服务端单向推送；注意 Nginx 默认可能缓冲响应，需要关闭缓冲。

流式响应有一个容易忽略的点：如果路由依赖了 `yield` 数据库会话，响应开始后依赖清理可能已经执行，生成器里再查数据库就会拿到已关闭的会话。流式接口建议在生成器内部自己管理资源。

### 10.6 后台任务

```python
sent_messages: list[str] = []


def write_log(message: str) -> None:
    sent_messages.append(message)


@app.post("/orders")
def create_order(item: str, background_tasks: BackgroundTasks):
    background_tasks.add_task(write_log, f"订单已创建: {item}")
    return {"item": item, "status": "created"}
```

实测先 `POST /orders?item=键盘`，再 `GET /sent`，得到 `["订单已创建: 键盘"]`。

`BackgroundTasks` 在响应返回后、同一进程内执行，适合发通知、写审计日志这类短任务。**不要拿它跑几分钟的作业**：进程重启会丢，多个 worker 之间也不共享。长任务用 Celery、RQ、Arq、Kafka 等队列。

### 10.7 WebSocket

```python
@app.websocket("/ws")
async def websocket_echo(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        while True:
            text = await websocket.receive_text()
            await websocket.send_text(f"echo: {text}")
    except WebSocketDisconnect:
        pass
```

测试里：

```python
with client.websocket_connect("/ws") as websocket:
    websocket.send_text("你好")
    assert websocket.receive_text() == "echo: 你好"
```

WebSocket 是有状态长连接。多 worker 部署时，连接会落在不同进程；需要广播时通常要接 Redis Pub/Sub 或专门的消息网关。

### 10.8 读请求头与 Cookie

```python
@app.get("/whoami")
def whoami(
    user_agent: Annotated[str | None, Header()] = None,
    session: Annotated[str | None, Cookie()] = None,
):
    return {"user_agent": user_agent, "session": session}
```

参数名 `user_agent` 会自动映射到请求头 `User-Agent`（下划线转连字符）。测试里设置 `User-Agent: pytest` 和 `session=abc123`，返回：

```json
{"user_agent": "pytest", "session": "abc123"}
```

### 10.9 CORS

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

浏览器跨域时，前端域名必须出现在 `allow_origins` 里。`allow_credentials=True` 时不能把 `allow_origins` 写成 `["*"]`，浏览器会拒绝；要么列明确域名，要么用正则/动态校验。

实测预检请求带 `Origin: http://localhost:5173`，响应头包含：

```text
access-control-allow-origin: http://localhost:5173
```

### 10.10 中间件

```python
class TimingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        started = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - started) * 1000
        response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.1f}"
        return response


app.add_middleware(TimingMiddleware)
```

实测 `/page` 响应头里有 `x-process-time-ms`。中间件适合做请求 ID、耗时统计、访问日志、通用鉴权。

`BaseHTTPMiddleware` 用起来简单，但对流式响应和 `contextvars` 有已知影响。极致性能场景可以写纯 ASGI 中间件，或者把逻辑放到 Nginx/网关。

### 10.11 自定义状态码

```python
@app.get("/teapot")
def teapot() -> JSONResponse:
    return JSONResponse(content={"detail": "I'm a teapot"}, status_code=418)
```

实测返回 418。状态码不是只能 200/404，业务语义明确时可以用 409、410、429 等，但不要自创非标准码。

## 11. 数据库：SQLAlchemy 接入

示例目录：[app_db](../03_web/01_FastAPI入门/app_db)

### 11.1 分层关系

```text
HTTP 请求
  └─ get_db()              每个请求一个 Session
       └─ 路由函数
            └─ crud.py     只做数据访问，第一个参数显式传 db
                 └─ models.py  ORM 模型 ↔ 数据库表
                      └─ Engine  连接池 ↔ SQLite/MySQL/Postgres
```

示例故意把 `Session` 作为第一个参数显式传给 CRUD 函数，而不是在函数内部创建全局连接。这样测试时可以换成内存库，业务代码也更容易复用。

### 11.2 Engine 与会话

[database.py](../03_web/01_FastAPI入门/app_db/database.py)：

```python
DB_PATH = Path(__file__).parent / "demo.db"
engine = create_engine(
    f"sqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- `create_engine` 管理连接池，一个进程通常只建一次。
- `SessionLocal` 是会话工厂，每个请求建一个 `Session`。
- SQLite 要 `check_same_thread=False`，因为 FastAPI/线程池可能在不同线程使用同一连接。
- `expire_on_commit=False` 让 `commit()` 后对象属性仍然可读，避免响应序列化时触发额外查询或 `DetachedInstanceError`。

### 11.3 模型

[models.py](../03_web/01_FastAPI入门/app_db/models.py)：

```python
class Base(DeclarativeBase):
    pass


class Item(Base):
    __tablename__ = "items"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), index=True)
    price_cents: Mapped[int]
    in_stock: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
```

这是 SQLAlchemy 2.x 的声明式写法：`Mapped[...]` 管类型，`mapped_column(...)` 管列属性。不要再抄 1.x 的 `Column(Integer, primary_key=True)`，虽然还能跑，但类型提示弱很多。

### 11.4 请求/响应模型与 ORM 模型分开

```python
class ItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    price_cents: int = Field(gt=0)
    in_stock: bool = True


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price_cents: int
    in_stock: bool
    created_at: datetime
```

为什么不全用一个模型：

- 创建时没有 `id`、`created_at`，用 `ItemCreate` 更准确。
- 响应时不应该暴露内部字段，用 `ItemOut` 过滤。
- 数据库结构变化时，API 契约可以保持稳定。

### 11.5 CRUD

[crud.py](../03_web/01_FastAPI入门/app_db/crud.py)：

```python
def create_item(db: Session, data: ItemCreate) -> Item:
    item = Item(**data.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def update_item(db: Session, item: Item, data: ItemUpdate) -> Item:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item
```

`commit()` 写库，`refresh()` 重新读取数据库生成的 `id`、`created_at` 等字段。失败时要 `rollback()`；示例为了聚焦主线没有写 try/except，生产代码应统一处理事务。

### 11.6 路由与分页

[main.py](../03_web/01_FastAPI入门/app_db/main.py)：

```python
@app.get("/items", response_model=ItemPage)
def list_items(
    db: DbSession,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    rows, total = crud.list_items(db, offset, limit)
    return ItemPage(total=total, items=rows)
```

分页返回总数和当前页：

```json
{"total": 1, "items": [{"id": 1, "name": "机械键盘", "price_cents": 19900}]}
```

`limit` 一定要有上限，否则 `?limit=999999` 会把内存打爆。

### 11.7 生命周期建表

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="SQLAlchemy 示例", lifespan=lifespan)
```

`create_all` 只适合学习和临时 demo。生产环境表结构变更要用 Alembic（第 14 节），否则改字段、加索引、数据迁移都没法追踪。

### 11.8 测试时换内存库

[test_db.py](../03_web/01_FastAPI入门/tests/test_db.py)：

```python
engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


db_main.app.dependency_overrides[get_db] = override_get_db
```

`StaticPool` 让内存库在多个连接之间共享同一个数据库，否则每个连接都是一个全新的空库。测试每个用例前 `drop_all` + `create_all`，互不影响。

### 11.9 换成 MySQL

只改连接串：

```python
DATABASE_URL = (
    "mysql+pymysql://root:root123456@127.0.0.1:3306/fastapi_demo?charset=utf8mb4"
)
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
```

需要装驱动：`uv add pymysql`（仓库已有）。生产建议加：

- `pool_pre_ping=True`：取连接前探活，避免 MySQL 8 小时断开。
- `pool_recycle=3600`：定期回收连接。
- 连接数按数据库上限和 worker 数计算。

### 11.10 时区坑（实测）

SQLite 的 `DateTime(timezone=True)` 并不会真的保存时区偏移。实测创建商品返回：

```json
{"created_at": "2026-12-17T13:57:28"}
```

而本机北京时间是 21:57。也就是说 SQLite 存的是 **UTC 时间但不带 `+00:00` 后缀**，前端如果直接当本地时间解析会差 8 小时。

建议：

- 数据库统一存 UTC。
- API 明确返回带时区的 ISO 8601，例如 `2026-12-17T13:57:28+00:00`。
- 前端负责转本地时区。
- 对时区要求高的业务用 PostgreSQL（`TIMESTAMPTZ`）或 MySQL 的 `DATETIME(6)` + 应用层统一处理。

### 11.11 N+1 查询

如果列表里每条记录都要再查关联表，会出现 1 次列表查询 + N 次关联查询。解决方式：

- SQLAlchemy：`selectinload` / `joinedload` 预加载。
- 只查需要的列：`select(Item.id, Item.name)`。
- 分页 + 索引。

示例没有关联表，先记住这个概念，后续做订单/用户关联时会遇到。

## 12. 分层项目：配置、JWT 鉴权与业务分层

示例目录：[app_project](../03_web/01_FastAPI入门/app_project)

### 12.1 目录结构

```text
app_project/
├─ app/
│  ├─ main.py                 # 应用装配：路由、生命周期、异常、CORS
│  ├─ core/
│  │  ├─ config.py            # pydantic-settings 配置
│  │  └─ security.py          # 密码哈希、JWT 签发/校验
│  ├─ db/
│  │  ├─ session.py           # Engine、SessionLocal、get_db
│  │  └─ models.py            # User、Item ORM 模型
│  ├─ schemas.py              # 请求/响应模型
│  ├─ services.py             # 业务逻辑 + 领域异常
│  └─ api/
│     ├─ deps.py              # 当前用户、数据库会话依赖
│     └─ routes/
│        ├─ auth.py           # 注册、登录、当前用户
│        └─ items.py          # 商品 CRUD
├─ migrations/                # Alembic 迁移
├─ alembic.ini
└─ Dockerfile
```

### 12.2 每层负责什么

| 层 | 文件 | 职责 | 不该做什么 |
| --- | --- | --- | --- |
| 接口层 | `api/routes/*.py` | 解析参数、调用 service、返回响应 | 不写复杂 SQL、不直接操作密码 |
| 业务层 | `services.py` | 业务规则、权限归属、查询、事务、领域异常 | 不依赖 FastAPI 的 `Request`/`HTTPException` |
| 数据层 | `db/*` | Engine、Session、ORM 模型 | 不决定 HTTP 状态码 |
| 模型层 | `schemas.py` | 输入输出契约、校验 | 不承载业务逻辑 |
| 基础设施 | `core/*` | 配置、安全、日志 | 不放业务规则 |

这样分层的好处：service 可以脱离 HTTP 单独测试；换 Web 框架时业务层不用重写；权限规则集中在一个地方。

### 12.3 配置：环境变量优先

[config.py](../03_web/01_FastAPI入门/app_project/app/core/config.py)：

```python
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
```

环境变量名是“前缀 + 字段名大写”：

```bash
export FASTAPI_DEMO_DATABASE_URL="sqlite://"
export FASTAPI_DEMO_SECRET_KEY="至少32字节的随机字符串"
export FASTAPI_DEMO_ACCESS_TOKEN_EXPIRE_MINUTES=60
```

`lru_cache` 保证配置只解析一次。测试里必须在导入应用模块**之前**设置环境变量，否则配置已经被缓存。

### 12.4 密码哈希

[security.py](../03_web/01_FastAPI入门/app_project/app/core/security.py)：

```python
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)
```

`PasswordHash.recommended()` 当前是 Argon2。密码永远不要明文存，也不要用 MD5/SHA1。`pwdlib` 是 FastAPI 作者维护的库，替代了旧的 `passlib` + `bcrypt` 组合。

### 12.5 JWT 登录流程

```text
1. POST /auth/token
   Content-Type: application/x-www-form-urlencoded
   username=demo&password=demo123456
        │
        ▼
2. 校验用户名密码（Argon2）
        │
        ▼
3. 签发 JWT：{"sub": "demo", "exp": ...}
        │
        ▼
4. 客户端保存 token
5. 后续请求：Authorization: Bearer <token>
        │
        ▼
6. OAuth2PasswordBearer 取出 token
   → 解码校验签名/过期时间
   → 查用户
   → 注入路由函数
```

### 12.6 登录接口为什么是表单

```python
@router.post("/token", response_model=Token)
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DbSession,
) -> Token:
    user = authenticate_user(db, form.username, form.password)
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=create_access_token(user.username))
```

`OAuth2PasswordRequestForm` 要求 `application/x-www-form-urlencoded`，不是 JSON。用 curl：

```bash
curl -X POST http://127.0.0.1:8011/auth/token \
  -d 'username=demo&password=demo123456'
```

如果前端发 `{"username": ...}` JSON，会得到 422。这是 FastAPI 登录接口最常见的坑。

### 12.7 当前用户依赖

[deps.py](../03_web/01_FastAPI入门/app_project/app/api/deps.py)：

```python
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: DbSession,
) -> User:
    try:
        payload = decode_access_token(token)
        username = payload.get("sub")
    except jwt.PyJWTError:
        raise CREDENTIALS_ERROR from None

    user = get_user_by_username(db, username) if username else None
    if user is None:
        raise CREDENTIALS_ERROR
    return user
```

几个细节：

- `tokenUrl="/auth/token"` 会让 `/docs` 出现 Authorize 按钮。
- JWT 的 `sub` 必须是字符串；传整数可能被某些库拒绝。
- `exp` 用 UTC 时间。
- 解码失败、用户不存在都返回 401，不要告诉攻击者“用户存在但密码错”。

### 12.8 密钥长度

本地测试时用 15 字节密钥，PyJWT 报了：

```text
InsecureKeyLengthWarning: The HMAC key is 15 bytes long, which is below the minimum recommended length of 32 bytes for SHA256.
```

HS256 的密钥至少 32 字节。生产环境用随机生成的长字符串，放在环境变量/密钥管理系统里，不要提交到 Git。

### 12.9 权限归属：401 与 403

```python
def update_item(db: Session, item_id: int, data: ItemUpdate, user: User) -> Item:
    item = get_item(db, item_id)
    if item.owner_id != user.id:
        raise NotItemOwner(item_id, user.id)
    ...
```

- 没登录 → 401。
- 登录了，但商品不是自己的 → 403。

实测 Bob 创建商品后，demo 用户去改，返回：

```json
{"error": "forbidden", "item_id": 1, "user_id": 1}
```

### 12.10 领域异常映射

[main.py](../03_web/01_FastAPI入门/app_project/app/main.py)：

```python
@app.exception_handler(ItemNotFound)
async def handle_item_not_found(request: Request, exc: ItemNotFound) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={"error": "item_not_found", "item_id": exc.item_id},
    )


@app.exception_handler(NotItemOwner)
async def handle_not_owner(request: Request, exc: NotItemOwner) -> JSONResponse:
    return JSONResponse(
        status_code=403,
        content={"error": "forbidden", "item_id": exc.item_id, "user_id": exc.user_id},
    )
```

service 只抛领域异常，HTTP 层统一翻译。这样以后要改成 gRPC 或其他协议，业务层不用动。

### 12.11 启动时建表并写演示账号

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        try:
            create_user(db, "demo", "demo123456")
        except UsernameAlreadyExists:
            logger.info("演示用户已存在")
    yield
```

这只适合学习。生产不要每次启动都 `create_all`，也不要把演示密码写进代码。

### 12.12 实际启动与请求

启动（已验证）：

```bash
cd "03_web/01_FastAPI入门/app_project"
uv run fastapi dev app/main.py --port 8014
```

实测链路：

```text
GET /health
-> {"status":"ok","app":"FastAPI 分层示例"}

POST /auth/token  (username=demo&password=demo123456)
-> 200，返回 {"access_token":"eyJ...","token_type":"bearer"}

POST /items  (Authorization: Bearer <token>)
-> 201 {"id":1,"name":"机械键盘","price_cents":19900,"owner_id":1,"created_at":"..."}

GET /items?limit=5
-> {"total":1,"items":[...]}

POST /items  (不带 token)
-> 401
```

## 13. 接口测试

示例目录：[tests](../03_web/01_FastAPI入门/tests)

### 13.1 跑测试

```bash
uv run pytest "03_web/01_FastAPI入门/tests" -q
```

实测输出：

```text
................                                                         [100%]
16 passed
```

另外静态检查：

```bash
uv run ruff check "03_web/01_FastAPI入门"
uv run ruff format --check "03_web/01_FastAPI入门"
```

实测 `All checks passed!`。

### 13.2 TestClient

```python
from fastapi.testclient import TestClient

client = TestClient(app)
response = client.get("/health")
assert response.status_code == 200
```

`TestClient` 基于 httpx，不需要真的启动 Uvicorn，也不占端口。它直接调用 ASGI 应用，适合单元/集成测试。

### 13.3 生命周期：用不用 `with`

```python
with TestClient(app) as client:
    ...
```

用 `with` 会触发 `lifespan` 的 startup/shutdown。分层项目的测试就是用这种方式，让建表和演示用户写入执行。

如果直接 `TestClient(app)` 不发请求，`lifespan` 不会执行。`app_db` 的测试自己建表，所以不需要 lifespan；分层项目依赖 startup 建表，所以用 `with`。

### 13.4 替换数据库依赖

```python
db_main.app.dependency_overrides[get_db] = override_get_db
```

测试用内存 SQLite，不碰真实文件库。每个用例前：

```python
Base.metadata.drop_all(engine)
Base.metadata.create_all(engine)
```

### 13.5 替换当前用户

```python
module.app.dependency_overrides[module.get_current_user] = lambda: {"name": "mock"}
try:
    ...
finally:
    module.app.dependency_overrides.clear()
```

不用真的走登录，就能测试需要登录的接口。记得在 `finally` 清理，避免影响下一个用例。

### 13.6 覆盖了哪些行为

| 模块 | 覆盖点 |
| --- | --- |
| `01_hello` | 路由、健康检查、OpenAPI |
| `02_params` | 路径/查询/枚举/多值/422 |
| `03_pydantic` | 校验、额外字段、201、404、PATCH、204 |
| `04_dependencies` | 401、依赖链、缓存、router 依赖、override |
| `05_errors` | 自定义 404、统一 422、未捕获 500 |
| `06_async` | 三种路由执行方式 |
| `07_responses` | 模板、静态、重定向、上传、流式、后台任务、WebSocket、CORS、中间件 |
| `app_db` | CRUD、分页、校验、内存库隔离 |
| `app_project` | 注册、登录、JWT、401/403、归属校验、删除 |

### 13.7 测试建议

- 正常路径：成功创建、查询、更新、删除。
- 边界：空字符串、0、超长、未知枚举、未知字段。
- 权限：未登录、token 过期、改别人的资源。
- 错误：资源不存在、重复用户名、数据库异常。
- 契约：`response_model` 字段是否稳定。
- 一致性：分页总数、排序、状态码。

测试不是越多越好，优先覆盖“钱、权限、数据一致性”相关的路径。

## 14. 数据库迁移：Alembic

示例目录：[app_project/migrations](../03_web/01_FastAPI入门/app_project/migrations)

### 14.1 为什么不一直用 `create_all`

`create_all` 只会“表不存在就建”，不会：

- 给已有表加字段。
- 改字段类型/长度。
- 加索引、外键。
- 回滚。
- 记录哪个环境执行过哪次变更。

Alembic 把每次结构变更写成版本文件，按顺序升级/回滚。

### 14.2 初始化

在 `app_project` 下执行过：

```bash
uv run alembic init migrations
```

生成 `alembic.ini`、`migrations/env.py`、`migrations/versions/`。

[env.py](../03_web/01_FastAPI入门/app_project/migrations/env.py) 关键改动：

```python
from app.core.config import get_settings
from app.db.models import Base

target_metadata = Base.metadata
config.set_main_option("sqlalchemy.url", get_settings().database_url)
```

这样连接串只从应用配置读，不在 `alembic.ini` 里重复维护。

### 14.3 生成并执行迁移

```bash
cd "03_web/01_FastAPI入门/app_project"
export FASTAPI_DEMO_DATABASE_URL="sqlite:///$PWD/alembic_demo.db"

uv run alembic revision --autogenerate -m "create users and items"
uv run alembic upgrade head
uv run alembic current
```

实测输出（节选）：

```text
Detected added table 'users'
Detected added index 'ix_users_username' on '('username',)'
Detected added table 'items'
Detected added index 'ix_items_name' on '('name',)'
Detected added index 'ix_items_owner_id' on '('owner_id',)'
Running upgrade  -> b8cf0f6f0c8a, create users and items
b8cf0f6f0c8a (head)
```

数据库里的表：

```text
[('alembic_version',), ('items',), ('users',)]
[('b8cf0f6f0c8a',)]
```

### 14.4 生成的迁移长什么样

[迁移文件](../03_web/01_FastAPI入门/app_project/migrations/versions/b8cf0f6f0c8a_create_users_and_items.py)：

```python
def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(length=50), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_users_username"), ["username"], unique=True)
    ...
```

SQLite 对 `ALTER TABLE` 支持有限，所以 `env.py` 里开了 `render_as_batch=True`，Alembic 会用“建新表 → 拷数据 → 改表名”的方式模拟 ALTER。

### 14.5 日常流程

```text
改 ORM 模型
   → alembic revision --autogenerate -m "说明"
   → 人工检查生成的迁移（autogenerate 不是万能的）
   → alembic upgrade head
   → 提交迁移文件到 Git
```

注意：

- `autogenerate` 可能漏掉索引、约束、数据迁移、列重命名。
- 数据迁移（比如给老数据补默认值）要手写 `op.execute(...)`。
- 生产执行前先在测试库跑一遍，并准备回滚方案。
- 多个环境（dev/test/prod）各自维护自己的 `alembic_version`。

## 15. 工程化检查清单

| 项 | 检查内容 |
| --- | --- |
| 配置 | 全部走环境变量；`.env` 不进 Git；密钥至少 32 字节 |
| 日志 | 访问日志 + 错误日志；带请求 ID；不打印密码/token |
| 错误 | 统一错误体；401/403/404/409/422 语义正确；不泄露堆栈 |
| 健康检查 | `/health` 只报进程状态；`/ready` 检查数据库/依赖 |
| 数据库 | 连接池参数合理；事务边界清晰；迁移用 Alembic |
| 安全 | 密码 Argon2/bcrypt；JWT 短过期；HTTPS；CORS 白名单 |
| 输入 | 所有外部输入走 Pydantic；分页有上限；上传有大小限制 |
| 性能 | 异步路由不写阻塞；列表分页 + 索引；避免 N+1 |
| 测试 | 正常/边界/权限/错误路径；CI 自动跑 |
| 部署 | 多 worker；优雅退出；健康探针；日志落地 |
| 依赖 | `uv.lock` 提交；镜像固定版本；定期升级安全补丁 |
| 可观测 | 指标、链路追踪、慢查询日志、告警 |

补充几条容易忽略的：

- **请求体大小**：Nginx/网关层限制 `client_max_body_size`，应用层也要限制上传大小。
- **超时**：调外部服务必须设超时，不要无限等。
- **重试**：只对幂等操作重试，并加退避。
- **限流**：登录、短信、下单等接口要防刷。
- **审计**：谁在什么时候改了哪条数据，必要时留审计日志。
- **数据备份**：迁移前备份，尤其是删列/改类型。

## 16. 部署

### 16.1 Uvicorn 多进程

开发：

```bash
uv run fastapi dev app/main.py
```

生产：

```bash
uv run uvicorn app.main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --workers 4 \
  --proxy-headers \
  --forwarded-allow-ips="*"
```

- 不要在生产开 `--reload`。
- `--workers` 是进程数，通常按 CPU 核数配置；每个 worker 独立内存、独立连接池。
- 多 worker 之间不共享内存状态。用 Redis/数据库做共享，不要用模块级字典存会话。
- `--proxy-headers` 让应用信任反向代理传来的 `X-Forwarded-*`。

### 16.2 Docker 镜像（本机已验证）

Dockerfile：[app_project/Dockerfile](../03_web/01_FastAPI入门/app_project/Dockerfile)

```dockerfile
FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.8 /uv /bin/uv

WORKDIR /srv

RUN uv pip install --system \
    "fastapi[standard]==0.168.0" \
    "uvicorn[standard]==0.57.0" \
    "sqlalchemy==2.1.10" \
    "alembic==1.20.1" \
    "pyjwt==2.15.1" \
    "pwdlib[argon2]==0.4.2"

COPY "03_web/01_FastAPI入门/app_project" ./app_project

WORKDIR /srv/app_project
ENV FASTAPI_DEMO_DATABASE_URL="sqlite:////data/app.db"
RUN mkdir -p /data

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

构建（在仓库根目录）：

```bash
docker build -f "03_web/01_FastAPI入门/app_project/Dockerfile" -t fastapi-demo .
```

实测：

```text
镜像大小：555MB
容器内版本：uvicorn 0.57.0 / fastapi 0.168.0
GET /health -> {"status":"ok","app":"FastAPI 分层示例"}
GET /docs   -> 200
POST /auth/token -> 200，返回 bearer token
```

说明与改进：

- 示例直接 `uv pip install` 固定版本，方便理解；生产更推荐给服务维护独立 `pyproject.toml` + `uv.lock`，再 `uv sync --frozen`，保证传递依赖也可复现。
- 镜像默认以 root 运行。生产应创建非 root 用户，并只给 `/data` 写权限。
- 数据库文件在容器内，容器删除就丢。生产用外部 MySQL/Postgres，或挂载持久卷。
- 构建上下文是仓库根目录，`.dockerignore` 已排除 `.venv`、`.git`、`docs` 等。

### 16.3 Docker Compose 示例（未在本机启动）

```yaml
services:
  api:
    build:
      context: .
      dockerfile: "03_web/01_FastAPI入门/app_project/Dockerfile"
    environment:
      FASTAPI_DEMO_DATABASE_URL: "mysql+pymysql://app:app123456@db:3306/fastapi"
      FASTAPI_DEMO_SECRET_KEY: "replace-with-a-32-byte-random-secret"
    ports:
      - "8000:8000"
    depends_on:
      db:
        condition: service_healthy

  db:
    image: mysql:8.4
    environment:
      MYSQL_DATABASE: fastapi
      MYSQL_USER: app
      MYSQL_PASSWORD: app123456
      MYSQL_ROOT_PASSWORD: root123456
    volumes:
      - mysql-data:/var/lib/mysql
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "127.0.0.1", "-proot123456"]
      interval: 5s
      timeout: 3s
      retries: 20

volumes:
  mysql-data:
```

这份 compose 是结构示意，没有在本机启动验证；真正使用前还要给镜像加 `pymysql`、配置迁移步骤和数据库初始化。

### 16.4 Nginx 反向代理（片段）

```nginx
server {
    listen 80;
    server_name api.example.com;

    client_max_body_size 10m;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /stream {
        proxy_pass http://127.0.0.1:8000;
        proxy_buffering off;
        proxy_read_timeout 3600s;
    }
}
```

HTTPS、证书、限流、WAF 通常都在这一层做。

### 16.5 SQLite 的生产边界

SQLite 适合：

- 本地开发、测试、单机小工具。
- 低并发、单进程写入。

不适合：

- 多 worker 同时写。
- 高并发写入。
- 需要复杂事务/行级锁的业务。

生产后端优先 MySQL/PostgreSQL。仓库里已有 MySQL 练习容器，切过去只需要改连接串 + 装驱动。

### 16.6 优雅退出

Uvicorn 收到 `SIGTERM` 会停止接收新请求，等待进行中的请求结束。要确保：

- 容器编排给足够的 `terminationGracePeriodSeconds`。
- 长任务不要绑在请求生命周期里。
- 数据库连接在 shutdown 时释放。
- 后台任务有重试/补偿机制。

## 17. 常见坑清单

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 参数明明合法却 422 | 类型/范围/枚举不匹配，或未知字段被 `forbid` | 看 422 的 `loc` 和 `msg` |
| 登录接口 422 | 发了 JSON，接口要表单 | 用 `application/x-www-form-urlencoded` |
| `/items` 被 307 到 `/items/` | 路由末尾斜杠不一致 | 统一 URL 约定（带不带尾斜杠） |
| `async def` 里一卡全卡 | 写了 `time.sleep` / 同步 IO | 改 `await` 或用普通 `def` |
| 响应序列化报 `DetachedInstanceError` | commit 后对象过期/会话已关 | `expire_on_commit=False`，或在会话内取完数据 |
| 流式接口查库报会话已关闭 | `yield` 依赖在响应开始后清理 | 生成器内部自管资源 |
| 时间差 8 小时 | SQLite 存 UTC 但不带时区 | API 显式返回时区，前端转本地 |
| 前端跨域失败 | CORS 没配或 origin 不匹配 | 配 `allow_origins` 白名单 |
| `allow_credentials=True` + `*` 无效 | 浏览器规范禁止 | 列明确域名 |
| 多 worker 登录态丢失 | 用了进程内字典/内存 | 用 Redis/数据库共享 |
| 密码/token 进日志 | 日志打了整个请求体/头 | 脱敏，禁止打印敏感字段 |
| Pydantic 报 `validator` 不存在 | 抄了 v1 教程 | 改 `field_validator` |
| 响应少了字段 | `response_model` 没声明该字段 | 检查响应模型 |
| 依赖每次执行多次 | 以为全局只算一次 | 缓存只在单请求内；需要时 `use_cache=False` |
| 动态路由抢了固定路由 | 注册顺序在前 | 固定路径先注册 |
| SQLite 多线程报错 | 连接跨线程 | `check_same_thread=False` |
| Alembic 检测不到模型 | `target_metadata` 没导入 Base | 在 `env.py` 导入模型 |

## 18. 学习路线与命令速查

### 18.0 先做小步练习

如果直接读文档觉得跨度大，先做 [配套练习](../03_web/01_FastAPI入门/exercises)。每个练习只新增一个知识点，模板文件里有 `TODO` 和自检命令，写完后运行：

```bash
uv run python "03_web/01_FastAPI入门/exercises/01_第一个路由_template.py"
```

看到 `练习 01 通过` 再进入下一个。10 个练习覆盖路由、参数、模型、错误、依赖、路由分组和异步，不涉及数据库。

### 18.1 建议顺序

| 阶段 | 目标 | 对应示例 |
| --- | --- | --- |
| 1 | 理解 HTTP、JSON、状态码 | 第 2 节 |
| 2 | 写出第一个路由，会看 `/docs` | `01_hello.py` |
| 3 | 掌握路径/查询参数与校验 | `02_params.py` |
| 4 | 用 Pydantic 定义请求/响应 | `03_pydantic.py` |
| 5 | 用依赖注入复用逻辑 | `04_dependencies.py` |
| 6 | 统一错误处理 | `05_errors.py` |
| 7 | 分清同步/异步 | `06_async.py` |
| 8 | 会模板、上传、流式、WS、中间件 | `07_responses.py` |
| 9 | 接数据库、写 CRUD、分页 | `app_db/` |
| 10 | 分层、配置、JWT、权限 | `app_project/` |
| 11 | 写接口测试 | `tests/` |
| 12 | 迁移与部署 | `migrations/`、`Dockerfile` |

学完这些，下一步可以补：

- 异步数据库（SQLAlchemy Async + asyncpg）。
- 任务队列（Celery / RQ / Arq）。
- 缓存（Redis）。
- 可观测性（OpenTelemetry、Prometheus、Sentry）。
- 网关/鉴权体系（OAuth2、OIDC、公司 SSO）。
- 压测（Locust / k6）与性能分析。

### 18.2 命令速查

```bash
# 安装依赖
uv add "fastapi[standard]"
uv add sqlalchemy alembic pyjwt "pwdlib[argon2]"
uv add --dev pytest

# 开发启动（单文件）
uv run fastapi dev "03_web/01_FastAPI入门/01_hello.py"

# 开发启动（包内导入）
cd "03_web/01_FastAPI入门"
uv run fastapi dev app_db/main.py

# 生产启动
cd "03_web/01_FastAPI入门/app_project"
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4

# 测试与检查
uv run pytest "03_web/01_FastAPI入门/tests" -q
uv run ruff check "03_web/01_FastAPI入门"
uv run ruff format --check "03_web/01_FastAPI入门"

# 迁移
cd "03_web/01_FastAPI入门/app_project"
uv run alembic revision --autogenerate -m "说明"
uv run alembic upgrade head
uv run alembic current
uv run alembic downgrade -1

# Docker
docker build -f "03_web/01_FastAPI入门/app_project/Dockerfile" -t fastapi-demo .
docker run --rm -p 8000:8000 fastapi-demo
```

### 18.3 文档入口

- Swagger UI：`http://127.0.0.1:8000/docs`
- OpenAPI JSON：`http://127.0.0.1:8000/openapi.json`
- 本仓库依赖说明：[uv-guide.md](./uv-guide.md)

## 19. 本机验证记录

以下命令与输出均在 2026-12-17 本机执行。

### 19.1 版本

```text
Python 3.13.18
fastapi=0.168.0
starlette=1.10.0
pydantic=2.14.4
sqlalchemy=2.1.10
uvicorn=0.57.0
pytest=9.2.0
alembic=1.20.1
pyjwt=2.15.1
pwdlib=0.4.2
```

### 19.2 测试与静态检查

```text
$ uv run pytest "03_web/01_FastAPI入门/tests" -q
................                                                         [100%]
16 passed

$ uv run ruff check "03_web/01_FastAPI入门"
All checks passed!

$ uv run ruff format --check "03_web/01_FastAPI入门"
32 files already formatted
```

### 19.3 真实服务与 JWT

```text
$ PYTHONPATH="03_web/01_FastAPI入门/app_project" \
  uv run uvicorn app.main:app --port 8011

GET /health -> {"status":"ok","app":"FastAPI 分层示例"}
GET /docs   -> 200
openapi title -> FastAPI 分层示例
POST /auth/token -> 200
POST /items (带 token) -> 201 {"id":1,"name":"机械键盘",...}
GET /items?limit=5 -> {"total":1,...}
POST /items (不带 token) -> 401
```

### 19.4 Alembic

```text
Detected added table 'users'
Detected added table 'items'
Running upgrade  -> b8cf0f6f0c8a, create users and items
alembic current -> b8cf0f6f0c8a (head)
sqlite tables -> [('alembic_version',), ('items',), ('users',)]
```

### 19.5 Docker

```text
$ docker build -f "03_web/01_FastAPI入门/app_project/Dockerfile" -t fastapi-demo .
$ docker run --rm -p 8012:8000 fastapi-demo

镜像大小：555MB
GET /health -> {"status":"ok","app":"FastAPI 分层示例"}
GET /docs   -> 200
POST /auth/token -> 200
容器内 uvicorn 0.57.0 / fastapi 0.168.0
```

### 19.6 未覆盖项

为了避免把“示意”写成“已验证”，明确列出：

- Docker Compose + MySQL 组合未在本机启动。
- Nginx 反向代理片段未实际部署。
- 多 worker、限流、OpenTelemetry、任务队列未在示例中实现。
- 异步数据库驱动未接入。

这些属于下一步工程化内容，不影响本文对 FastAPI 主链路的理解。
