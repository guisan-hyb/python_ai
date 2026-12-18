# syntax=docker/dockerfile:1
# 构建上下文必须是仓库根目录：
#   docker build -f "03_web/01_FastAPI入门/app_project/Dockerfile" -t fastapi-demo .
FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.8 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /srv

# 示例只装应用真正需要的包，版本与仓库 uv.lock 一致。
# 真实项目更推荐为服务维护独立 pyproject.toml + uv.lock，再 uv sync --frozen。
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
