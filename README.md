# python_ai

Python 学习仓库，主要内容：

| 目录 | 内容 |
| --- | --- |
| `01_base/` | Python 基础语法练习，按主题分章节（变量与逻辑控制、文件、……） |
| `02_advanced/` | 面向对象、闭包与装饰器、多进程、多线程、协程、网络编程等进阶练习 |
| `03_web/` | FastAPI 后端学习：路由、参数、Pydantic、依赖注入、数据库、JWT、测试与部署 |
| `py-learn/` | 系统的 Python 全栈 + AI Agent 学习工程：18 课讲义、12 组练习与参考答案、综合看板项目、FastAPI 服务与测试 |

## 文档索引

- [uv 使用指南](docs/uv-guide.md)：依赖管理、Python 版本、虚拟环境、镜像配置与故障排查。
- [FastAPI 全景入门](docs/fastapi-guide.md)：从 HTTP 基础到数据库、鉴权、测试与部署。

整个 `python_ai` 是一个 uv workspace，共用根目录的 `pyproject.toml`、`uv.lock` 和 `.venv`；`py-learn/` 是其中的 workspace 成员，保留自己的包配置与依赖声明。日常在根目录使用 `uv sync --all-packages` 和 `uv run`，不需要手动激活 `.venv`。

## 快速开始

在仓库根目录执行：

```bash
uv sync --all-packages           # 按根目录 uv.lock 重建整个工作区环境
uv run python py-learn/lessons/01_variables_types.py
```

进入学习工程后执行测试和检查：

```bash
cd py-learn
uv run pytest -q                 # 跑测试
uv run ruff check .              # 静态检查
```

需要严格校验锁文件、排查环境问题或切换到新机器时，先读 [uv 使用指南](docs/uv-guide.md)。

## 多机协作约定

同一个仓库在两台机器上开发，各自负责不同目录（本机 `py-learn/`，另一台 `01_base/` 与新增章节），
日常只需「先拉后推」：

```bash
git pull --rebase     # 先 rebase 拉取
git add -A && git commit -m "..."
git push
```

不同目录的改动由 Git 自动三方合并，一般不会冲突。真正需要留意的只有这几处：

- 根目录 `pyproject.toml`、`uv.lock` —— 整个 workspace 共用依赖与锁文件，依赖变更建议只在一台机器上做，另一台 `pull` 后执行 `uv sync --all-packages`
- `py-learn/pyproject.toml` —— `py-learn` 成员自己的依赖声明；修改后同样会更新根目录的 `uv.lock`
- `py-learn/README.md`、本文件 —— 两边同时改同一段才会冲突
- 同一课练习文件 —— 别在两台机器上同时改同一个文件

被 `push` 拒绝时不要强推，先 `git pull --rebase` 再推。

## 提交身份

本仓库使用独立的公开身份，**不要**使用公司邮箱或公司 SSH 配置：

```bash
git config --local user.name  "guisan-hyb"
git config --local user.email "hybsfcbztk@outlook.com"
```

SSH 使用 `~/.ssh/id_ed25519_github`，在 `~/.ssh/config` 中由 `Host github.com` 单独指定。

## 不要提交的内容

`.venv/`、`__pycache__/`、`.pytest_cache/`、`.ruff_cache/`、`.env`、`.vscode/` 均已写入 `.gitignore`，
提交前可用 `git status --porcelain` 确认没有误纳入。
