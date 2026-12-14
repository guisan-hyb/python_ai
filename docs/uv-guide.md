# uv 使用指南

本文是一份面向日常开发与协作的 uv 实战手册。命令以 **uv 0.13.10** 和 uv 官方文档为准（核对日期：2026-12-15），示例优先使用 Windows PowerShell，并在有差异处标注 macOS / Linux 写法。

当前仓库 `python_ai` 已经是一个 **uv workspace**：根目录的 `pyproject.toml` 负责 workspace 配置和基础、进阶示例的公共依赖，[`py-learn/`](../py-learn/) 是其中的成员，保留自己的包配置和依赖声明。整个仓库共用根目录的 `uv.lock` 与 `.venv`，**不需要再执行 `uv init`**。

## 1. uv 是什么

uv 是用 Rust 编写的 Python 工具链，把下面这些常见工作统一到一个命令中：

| 想做的事 | 以前常用 | uv 中的做法 |
| --- | --- | --- |
| 安装和管理 Python | pyenv、系统安装包 | `uv python` |
| 创建虚拟环境 | `venv`、conda | `uv venv` |
| 安装并锁定依赖 | `pip`、`pip-tools`、Poetry | `uv add`、`uv lock`、`uv sync` |
| 在项目环境中执行命令 | 先激活环境再运行 | `uv run` |
| 临时运行命令行工具 | `pipx` | `uvx` |
| 管理全局命令行工具 | `pipx` | `uv tool` |

uv 的核心模型很简单：

```text
pyproject.toml  声明依赖和项目配置
       │
       ▼
   uv.lock      锁定每个包解析后的精确版本
       │
       ▼
    .venv       当前机器上的可执行环境
```

### 关键文件

| 文件 / 目录 | 作用 | 是否提交到 Git |
| --- | --- | --- |
| 根目录 `pyproject.toml` | 声明 workspace 成员、公共依赖及跨目录配置 | 是 |
| `py-learn/pyproject.toml` | `py-learn` 成员自己的依赖、开发组、测试与打包配置 | 是 |
| 根目录 `uv.lock` | 锁定整个 workspace 的直接和间接依赖，兼容不同系统与 Python 版本 | **是** |
| `.python-version` | 指定项目默认使用的 Python 版本 | 是 |
| 根目录 `.venv/` | 整个 workspace 共用的虚拟环境，与平台和路径有关 | 否 |
| uv 全局缓存 | 复用下载过的包和构建产物，位于仓库之外 | 否 |

> 不要手动编辑 `uv.lock`。需要更新时运行 `uv lock`、`uv add`、`uv remove` 等命令。

## 2. 安装与升级 uv

### Windows

官方独立安装脚本（PowerShell）：

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

也可以使用 WinGet：

```powershell
winget install --id=astral-sh.uv -e
```

### macOS / Linux

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

macOS 也可以用 Homebrew：

```bash
brew install uv
```

### 其他方式与升级

也可以用 `pipx install uv` 或 `pip install uv` 安装。安装完成后**重新打开终端**，确认版本：

```bash
uv --version
uvx --version
```

- 独立安装脚本安装的 uv：`uv self update`
- WinGet：`winget upgrade --id astral-sh.uv -e`
- Homebrew：`brew upgrade uv`
- pipx：`pipx upgrade uv`

建议只保留一种主要安装来源，避免 PATH 中出现多个版本的 `uv`。

如果 Windows 提示找不到 `uv`，先重开终端；独立安装脚本默认把可执行文件放到 `%USERPROFILE%\.local\bin`，请确认它已加入 `PATH`。

## 3. 在本仓库快速开始

在仓库根目录执行：

```powershell
cd C:\Users\Mycode\python_ai
uv sync --all-packages
uv run python py-learn/lessons/01_variables_types.py
uv run --directory py-learn pytest -q
uv run --directory py-learn ruff check .
```

对应动作如下：

- `uv sync --all-packages`：创建或更新**根目录** `.venv`，按根 `uv.lock` 安装根项目和 `py-learn` 成员的全部依赖及默认开发组。当前根项目是非打包应用，普通 `uv sync` 只同步根项目，因此必须带 `--all-packages`。
- `uv run ...`：在工作区环境中执行命令；必要时 uv 会自动先同步环境，通常**无需手动激活 `.venv`**。
- `--directory py-learn`：把工作目录切到 `py-learn/` 后再运行测试或 ruff，因此它仍会读取该成员的 `pyproject.toml` 配置。
- 如果本机还没有 Python 3.13，uv 默认会自动下载；也可以提前执行 `uv python install 3.13`。

### 本仓库常用命令

在仓库根目录执行：

| 目标 | 命令 |
| --- | --- |
| 跑第一课 | `uv run python py-learn/lessons/01_variables_types.py` |
| 做练习 | `uv run python py-learn/exercises/ex03.py` |
| 运行测试 | `uv run --directory py-learn pytest -q` |
| 静态检查 | `uv run --directory py-learn ruff check .` |
| 格式化 | `uv run --directory py-learn ruff format .` |
| 启动 FastAPI 示例 | `uv run --directory py-learn uvicorn api.main:app --reload` |
| 启动 Streamlit 看板 | `uv run --directory py-learn streamlit run projects/live_dashboard/app.py` |
| 查看整个 workspace 依赖树 | `uv tree` |

### 依赖应该加在哪里

- 给 `01_base/`、`02_advanced/` 等根目录教学代码加包：在仓库根目录执行 `uv add <包名>`，写入根 `pyproject.toml`。
- 给 `py-learn/` 单独加包：进入 `py-learn/` 后执行 `uv add <包名>`，写入 `py-learn/pyproject.toml`，锁文件仍更新根目录的 `uv.lock`。
- 无论是哪一层执行 `uv add` / `uv remove` / `uv lock`，环境和锁都由 workspace 根统一管理。

## 4. 日常项目工作流

### 4.1 新建项目

创建应用型项目：

```bash
uv init --app hello-uv --python 3.13
cd hello-uv
```

只想要一个最小 `pyproject.toml` 时：

```bash
uv init --bare hello-uv
```

`--app` 适合 Web 服务、命令行程序等应用；`--lib` 适合发布为包的库。已经在 Git 仓库中的子目录运行时，uv 默认会识别现有仓库，不会额外嵌套 `.git`。如果在已有 uv workspace 内新建项目，`uv init` 会自动把新目录加入 workspace 成员，不需要再为它单独创建 `.venv`。

### 4.2 添加、修改与删除依赖

```bash
uv add httpx
uv add "httpx>=0.28,<1"
uv add --dev pytest
uv add --group docs mkdocs
uv add --optional web fastapi
uv remove httpx
```

说明：

- 包名带 `>=`、`<` 等约束时，在 PowerShell 和 Bash 中都建议加引号。
- `uv add --dev` 是 `uv add --group dev` 的别名，写入 `[dependency-groups]` 的 `dev` 组；uv 默认会安装 `dev` 组。
- `--group <name>` 写入普通依赖组，不会进入发布包的元数据；这类组可用 `uv sync --group docs` 或 `--all-groups` 选择。
- `--optional <extra>` 写入 `[project.optional-dependencies]`；使用时通过 `uv sync --extra web` 或 `--all-extras` 启用。

`uv add` 会同时完成三件事：更新 `pyproject.toml`、更新 `uv.lock`、同步 `.venv`。

### 4.3 同步、锁定与升级

```bash
uv sync
uv lock
uv lock --check
uv lock --upgrade-package httpx
uv lock --upgrade
uv sync --check
```

几个容易混淆的动作：

| 命令 | 行为 |
| --- | --- |
| `uv sync` | 让环境与 `pyproject.toml` / `uv.lock` 一致；必要时重新锁定。本仓库根目录要加 `--all-packages` |
| `uv lock` | 只重新解析并更新 `uv.lock`，不修改环境 |
| `uv lock --upgrade-package httpx` | 只允许指定包升级，其余包尽量保持原锁定版本 |
| `uv lock --upgrade` | 在 `pyproject.toml` 约束范围内升级全部依赖 |
| `uv sync --check` | 只检查环境是否同步，不同步时返回非零退出码 |
| `uv lock --check` | 只检查锁文件是否与项目声明一致 |

`uv sync` 默认是**精确同步**：未在当前项目依赖中声明的额外包会被移出 `.venv`。因此不要在项目环境里长期用 `uv pip install` 安装临时依赖；需要时用 `uv run --with`，确实要加入项目则用 `uv add`。

如果只是想改锁文件版本，而 `pyproject.toml` 的版本范围本身也需要调整，仍然用 `uv add "包名>=新版本"`。

### 4.4 检查依赖

```bash
uv tree
uv pip list
uv audit --locked
```

- `uv tree`：按项目依赖关系展示依赖树。
- `uv pip list`：查看当前环境里实际安装的包，包含间接依赖。
- `uv audit --locked`：检查已知漏洞和不利状态，需要联网。

## 5. 用 `uv run` 执行命令

`uv run` 是日常最常用的入口：

```bash
uv run python app.py
uv run pytest -q
uv run python -m http.server 8000
```

规则：

- `uv run` 后面的参数交给被执行的程序；uv 自己的选项要写在命令前面。
- 在项目内运行时，uv 会自动使用项目的 `.venv` 并补齐依赖；默认采用“非精确同步”，不会主动删除额外包。
- 需要绝对保持锁文件不变时，可用 `uv run --locked ...`。
- 不想自动同步时可加 `--no-sync`。

### 一次性补充依赖

某个包只想临时用一次，不想写入 `pyproject.toml`：

```bash
uv run --with rich python -c "from rich import print; print('hello')"
```

也可以指定只在本次运行加载环境变量文件：

```bash
uv run --env-file .env python app.py
```

在项目中，`--with` 会把临时依赖叠加到项目环境之上，而不修改项目依赖声明。

## 6. 可复现性：`--locked`、`--frozen` 与 CI

三个参数的区别：

| 参数 | 是否检查锁文件与声明一致 | 是否修改锁文件 | 适用场景 |
| --- | --- | --- | --- |
| 默认 | 必要时自动更新 | 可以 | 本地开发 |
| `--locked` | 是，不一致直接失败 | 否 | CI、发布前校验、多人协作防意外漂移 |
| `--frozen` | 否，直接用现有锁文件 | 否 | 明确知道锁文件正确，要求完全离线/不检查时 |

普通单项目在 CI 中推荐：

```bash
uv sync --locked
uv run --locked pytest -q
```

当前 workspace 在仓库根目录对应为：

```bash
uv sync --locked --all-packages
uv run --locked --directory py-learn pytest -q
```

如果 `uv sync --locked` 报锁文件过期，先在本地运行：

```bash
uv lock
uv sync
git diff -- pyproject.toml uv.lock
```

确认锁文件改动符合预期后，把 `pyproject.toml` 和 `uv.lock` 一起提交。

## 7. 单文件脚本与 PEP 723

uv 支持把 Python 版本和依赖直接写在单个 `.py` 文件里，这就是 PEP 723 内联元数据。

### 创建与添加依赖

```bash
uv init --script task.py --python 3.13
uv add --script task.py httpx
uv run task.py
```

`uv init --script` 会在脚本顶部生成类似下面的元数据块：

```python
# /// script
# requires-python = ">=3.13"
# dependencies = [
#     "httpx",
# ]
# ///
```

`uv run task.py` 会根据这个元数据创建隔离的临时环境，不需要事先建项目或激活虚拟环境。

### 锁定脚本依赖

脚本不会像项目那样自动生成锁文件，需要显式执行：

```bash
uv lock --script task.py
```

它会在脚本旁边生成 `task.py.lock`。之后的 `uv run task.py`、`uv add --script task.py ...` 会复用并维护该锁文件。需要严格校验时使用：

```bash
uv run --locked task.py
```

如果脚本没有第三方依赖，直接运行即可：

```bash
uv run hello.py
```

## 8. 用 `uvx` 临时运行工具

`uvx` 等价于 `uv tool run`，会把工具安装到隔离的临时环境中执行，不污染当前项目。

```bash
uvx ruff check .
uvx ruff@0.17.7 check .
uvx --from httpie http GET https://example.com
uvx --with mkdocs-material mkdocs serve
```

要点：

- `ruff@0.17.7`：固定工具版本；`ruff@latest` 可强制最新版。
- `--from httpie`：包名与命令名不同时使用；这里安装 `httpie`，运行 `http`。
- `--with mkdocs-material`：运行 `mkdocs` 时额外加载插件包。

### 区分 `uvx` 与 `uv run`

| 场景 | 推荐命令 |
| --- | --- |
| 工具需要读取当前项目的依赖、源码或锁定版本 | `uv run <工具>` |
| 临时运行一个独立 CLI 工具 | `uvx <工具>` |

例如在 `py-learn/` 中，`pytest` 和 `ruff` 已经写在 `dev` 依赖组里，应使用 `uv run pytest`、`uv run ruff`，这样会严格使用锁文件中的版本；直接运行 `uvx pytest` 或 `uvx ruff` 可能拿到不同版本，且看不到项目依赖。

### 全局安装常用工具

经常使用的工具可以持久安装：

```bash
uv tool install ruff
uv tool list
uv tool upgrade ruff
uv tool uninstall ruff
uv tool update-shell
```

`uv tool update-shell` 用于确保工具可执行目录被加入 `PATH`。如果该目录还不在 `PATH` 中，安装工具时 uv 也会给出提示。

## 9. 管理 Python 版本

uv 可以直接下载并管理 CPython、PyPy 等解释器，不依赖系统 Python。

```bash
uv python list
uv python list --only-installed
uv python install 3.13
uv python pin 3.13
uv python find 3.13
uv python uninstall 3.12
```

- `uv python install 3.13`：安装最新的 3.13 补丁版本。
- `uv python pin 3.13`：把 `3.13` 写入当前项目的 `.python-version`。
- `uv python find 3.13`：输出 uv 查找到的解释器路径。
- uv 默认会在需要时自动下载合适的 Python；如需禁止自动下载，可用 `--no-python-downloads`。

本仓库根目录和 `py-learn/` 的 `.python-version` 均为 `3.13`，根 `pyproject.toml` 与 `py-learn/pyproject.toml` 也都要求 `>=3.13`，整个 workspace 统一使用 Python 3.13，不要改回 3.12。

查看实际解释器：

```bash
uv run python --version
uv run python -c "import sys; print(sys.executable)"
```

## 10. 虚拟环境、激活与 VSCode

使用 `uv run` 时不需要激活虚拟环境。只有需要让其他工具直接读取环境时，才手动创建或激活。

### 手动创建与重建

```bash
uv venv
uv venv --clear .venv
uv sync --all-packages
```

一般不建议自己重建环境；遇到环境损坏时，删除根目录 `.venv` 后重新 `uv sync --all-packages` 即可。也可以用 `uv venv --clear .venv` 生成空环境，再 `uv sync --all-packages` 装回整个 workspace 的依赖。

### 激活环境

Windows PowerShell：

```powershell
.\.venv\Scripts\Activate.ps1
```

Windows CMD：

```bat
.venv\Scripts\activate.bat
```

macOS / Linux：

```bash
source .venv/bin/activate
```

如果 PowerShell 因执行策略阻止 `Activate.ps1`，最简单的方式是继续使用 `uv run`，无需修改系统策略。

### VSCode 解释器

用 VSCode 打开仓库后，整个 workspace 选择同一个解释器：

- Windows：`.venv\Scripts\python.exe`
- macOS / Linux：`.venv/bin/python`

如果解释器列表里没有，先在仓库根目录执行一次 `uv sync --all-packages`，再刷新解释器列表。

## 11. 镜像、索引与网络配置

### 默认索引与附加索引

uv 默认使用 PyPI。相关选项：

- `--default-index <URL>`：替换默认索引；对应环境变量 `UV_DEFAULT_INDEX`。
- `--index <URL>`：追加其他索引；对应环境变量 `UV_INDEX`。
- `--index-url`、`--extra-index-url`、`UV_INDEX_URL`：旧式接口，当前版本已标记为弃用，建议改用上面的新写法。

临时使用镜像：

```powershell
uv sync --all-packages --default-index https://pypi.tuna.tsinghua.edu.cn/simple
```

设置仅当前终端会话生效的环境变量：

```powershell
$env:UV_DEFAULT_INDEX = "https://pypi.tuna.tsinghua.edu.cn/simple"
uv sync --all-packages
```

macOS / Linux：

```bash
export UV_DEFAULT_INDEX="https://pypi.tuna.tsinghua.edu.cn/simple"
uv sync --all-packages
```

> 上面的清华 PyPI 镜像只是第三方示例，并非 uv 官方服务；如遇同步延迟或不可用，可换回官方 PyPI 或使用所在团队认可的可信镜像。

### 用户级持久配置

用户级配置适合放“这台机器自己的镜像”，不必提交到仓库。

- Windows：`%APPDATA%\uv\uv.toml`
- macOS / Linux：`~/.config/uv/uv.toml`

内容示例：

```toml
[[index]]
url = "https://pypi.tuna.tsinghua.edu.cn/simple"
default = true
```

### 项目级配置

如果整个团队和 CI 都能访问内部镜像，可以写在项目的 `pyproject.toml`：

```toml
[[tool.uv.index]]
name = "corp"
url = "https://pypi.example.com/simple"
default = true
```

项目里的 `uv.toml` 使用顶层 `[[index]]`。配置优先级从高到低为：项目级、用户级、系统级；同一目录同时存在 `uv.toml` 和 `pyproject.toml` 时，`uv.toml` 优先，且该目录中 `[tool.uv]` 会被忽略。

项目级镜像会随仓库共享，必要时还需要重写 `uv.lock`，因此个人镜像优先用用户级配置或环境变量。

### 私有索引认证

不要把用户名、密码写入 `pyproject.toml`、`uv.toml` 或 Git。对于命名索引 `corp`，可使用环境变量：

```powershell
$env:UV_INDEX_CORP_USERNAME = "your-user"
$env:UV_INDEX_CORP_PASSWORD = "your-token"
```

### 代理、企业证书与离线

uv 会遵循常见的 `HTTP_PROXY`、`HTTPS_PROXY`、`NO_PROXY` 代理环境变量。企业根证书未被 uv 内置证书包信任时，可让 uv 使用系统证书库：

```bash
uv sync --all-packages --system-certs
```

或设置 `UV_SYSTEM_CERTS=1`。不要用 `--allow-insecure-host` 绕过证书校验，除非你完全清楚其风险。

网络受限但所需包都已缓存时：

```bash
uv sync --locked --all-packages --offline
```

## 12. 缓存与清理

uv 会把下载的包、元数据和构建产物放在全局缓存中。缓存位置和大小可以查看：

```bash
uv cache dir
uv cache size
```

常用维护命令：

```bash
uv cache prune
uv cache clean ruff
uv cache clean
```

- `uv cache prune`：清理无用的缓存条目，优先使用这个命令。
- `uv cache clean <包名>`：只清理某个包的缓存。
- `uv cache clean`：清空整个 uv 缓存，下一次安装会重新下载并构建依赖。

如果 Windows 上跨磁盘安装出现 hardlink（硬链接）相关错误，可临时改用复制模式：

```powershell
$env:UV_LINK_MODE = "copy"
uv sync --all-packages
```

macOS / Linux 对应：

```bash
UV_LINK_MODE=copy uv sync --all-packages
```

## 13. pip 兼容接口与迁移

### 从 `requirements.txt` 迁移到项目模式

如果目录里只有 `requirements.txt`，且还没有 `pyproject.toml`：

```bash
uv init --bare
uv add -r requirements.txt
uv lock
uv sync
```

如果项目已经有 `pyproject.toml`，跳过 `uv init`，直接执行 `uv add -r requirements.txt`。迁移后核对 `pyproject.toml` 与 `uv.lock`，再把依赖管理方式切换到 `uv add` / `uv sync`。

### 继续使用 pip 风格命令

uv 提供低层兼容接口，适合临时项目或必须沿用 requirements 文件的场景：

```bash
uv venv
uv pip install -r requirements.txt
uv pip list
uv pip freeze
uv pip compile requirements.in -o requirements.txt
```

注意：`uv pip install`、`uv pip uninstall` 不会更新 `pyproject.toml` 和 `uv.lock`。在 uv 项目里直接向 `.venv` 安装额外包，后续精确同步时这些包可能被移除。

### 从锁文件导出 `requirements.txt`

```bash
uv export --locked --no-hashes --output-file requirements.txt
```

导出文件用于只接受 `requirements.txt` 的部署或审计工具；项目本身的真实来源仍是 `pyproject.toml` + `uv.lock`。

## 14. 常见问题排查

| 现象 | 常见原因与处理 |
| --- | --- |
| `uv` 不是可识别的命令 | 安装后重开终端；检查 `%USERPROFILE%\.local\bin` 或 `~/.local/bin` 是否在 `PATH` |
| `uv sync --locked --all-packages` 失败，提示锁文件过期 | 执行 `uv lock`，检查并提交更新后的 `uv.lock` |
| 刚改了依赖声明，环境却没变化 | 保存后执行 `uv sync --all-packages`；约束没变但想升级到范围内最新版时，用 `uv lock --upgrade-package <包>` 再 `uv sync --all-packages` |
| `uv pip install` 装的包在同步后消失 | `uv sync --all-packages` 默认精确同步，会删除未声明的包；改用 `uv add` 声明依赖，或临时用 `uv run --with` |
| 直接运行 `python` 导入失败，但 `uv run` 正常 | 选错了系统 Python；始终用 `uv run python`，或在 IDE 中选择 `.venv` 中的解释器 |
| `uvx pytest` / `uvx ruff` 看不到项目依赖或版本不对 | `uvx` 使用临时隔离环境；项目内的工具改用 `uv run pytest` / `uv run ruff` |
| 下载很慢或连接 PyPI 超时 | 配置可信镜像或代理；首次安装较慢，后续会复用 uv 缓存 |
| 公司网络下 TLS 证书校验失败 | 配好系统代理和证书，尝试 `uv sync --all-packages --system-certs`；不要直接关闭证书校验 |
| 离线同步失败 | 离线模式只能使用已缓存内容；先联网执行一次 `uv sync --all-packages` 或 `uv lock` |
| Windows 报 hardlink / 磁盘链接错误 | 设置 `UV_LINK_MODE=copy` 后重试 |
| Python 版本与项目要求不一致 | 执行 `uv python install 3.13`，并确认仓库根目录和 `py-learn/.python-version` 均为 `3.13` |
| 环境状态异常、依赖损坏 | 删除根目录 `.venv` 后重新 `uv sync --all-packages`；不要手动改 `.venv` 里的包 |
| 只改了 `pyproject.toml` 但忘了锁文件 | `uv lock --check` 可以提前发现问题；CI 用 `uv sync --locked --all-packages` 拦截 |

需要查看某个命令的当前版本支持的全部参数时，优先运行：

```bash
uv help <command>
```

例如 `uv help sync`、`uv help tool`、`uv help python`。

## 15. 常用命令速查

| 场景 | 命令 |
| --- | --- |
| 查看版本 | `uv --version` |
| 更新独立安装的 uv | `uv self update` |
| 创建项目 | `uv init --app demo --python 3.13` |
| 安装 Python | `uv python install 3.13` |
| 锁定项目 Python | `uv python pin 3.13` |
| 同步环境 | `uv sync` |
| 同步整个 workspace | `uv sync --all-packages` |
| 严格按锁文件同步整个 workspace | `uv sync --locked --all-packages` |
| 添加运行时依赖 | `uv add httpx` |
| 添加开发依赖 | `uv add --dev pytest` |
| 删除依赖 | `uv remove httpx` |
| 更新单个包 | `uv lock --upgrade-package httpx` |
| 更新全部包 | `uv lock --upgrade` |
| 只更新锁文件 | `uv lock` |
| 检查锁文件 | `uv lock --check` |
| 检查环境 | `uv sync --check` |
| 执行项目命令 | `uv run pytest -q` |
| 临时叠加依赖运行 | `uv run --with rich python script.py` |
| 加载 `.env` 运行 | `uv run --env-file .env python app.py` |
| 初始化单文件脚本 | `uv init --script task.py --python 3.13` |
| 给脚本加依赖 | `uv add --script task.py httpx` |
| 锁定脚本 | `uv lock --script task.py` |
| 临时运行工具 | `uvx ruff check .` |
| 全局安装工具 | `uv tool install ruff` |
| 查看工具 | `uv tool list` |
| 升级工具 | `uv tool upgrade ruff` |
| 卸载工具 | `uv tool uninstall ruff` |
| 查看依赖树 | `uv tree` |
| 查看缓存位置 | `uv cache dir` |
| 清理无用缓存 | `uv cache prune` |
| 导出 requirements | `uv export --locked --no-hashes -o requirements.txt` |
| 安全检查 | `uv audit --locked` |

## 16. 官方参考

- uv 文档首页：<https://docs.astral.sh/uv/>
- 安装：<https://docs.astral.sh/uv/getting-started/installation/>
- 项目工作流：<https://docs.astral.sh/uv/guides/projects/>
- 单文件脚本：<https://docs.astral.sh/uv/guides/scripts/>
- CLI 工具：<https://docs.astral.sh/uv/guides/tools/>
- Python 版本：<https://docs.astral.sh/uv/concepts/python-versions/>
- 锁定与同步：<https://docs.astral.sh/uv/concepts/projects/sync/>
- 配置文件：<https://docs.astral.sh/uv/concepts/configuration-files/>
- 包索引与镜像：<https://docs.astral.sh/uv/concepts/indexes/>
- 缓存：<https://docs.astral.sh/uv/concepts/cache/>
- 环境变量：<https://docs.astral.sh/uv/reference/environment/>
- CLI 参考：<https://docs.astral.sh/uv/reference/cli/>
