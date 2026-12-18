"""进阶响应：HTML 模板、静态文件、上传、流式、后台任务、WebSocket、中间件。

运行：
    uv run fastapi dev 03_web/01_FastAPI入门/07_responses.py

访问 /page 看 Jinja2 模板，/docs 里可以试上传与 Cookie/Header 参数。
"""

import time
from pathlib import Path
from typing import Annotated

from fastapi import (
    BackgroundTasks,
    Cookie,
    FastAPI,
    File,
    Form,
    Header,
    Request,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.base import BaseHTTPMiddleware

BASE_DIR = Path(__file__).parent

app = FastAPI(title="进阶响应演示")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class TimingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        started = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - started) * 1000
        response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.1f}"
        return response


app.add_middleware(TimingMiddleware)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

sent_messages: list[str] = []


def write_log(message: str) -> None:
    sent_messages.append(message)


@app.get("/page", response_class=HTMLResponse)
def page(request: Request) -> HTMLResponse:
    context = {
        "title": "FastAPI 模板页",
        "items": ["路由", "参数", "Pydantic 模型"],
    }
    return templates.TemplateResponse(request, "index.html", context)


@app.get("/old")
def old_url() -> RedirectResponse:
    return RedirectResponse(url="/page", status_code=307)


@app.get("/teapot")
def teapot() -> JSONResponse:
    return JSONResponse(content={"detail": "I'm a teapot"}, status_code=418)


@app.post("/upload")
async def upload(
    file: Annotated[UploadFile, File()],
    note: Annotated[str, Form()] = "",
) -> dict[str, object]:
    content = await file.read()
    return {
        "filename": file.filename,
        "content_type": file.content_type,
        "size": len(content),
        "note": note,
    }


@app.get("/stream")
def stream() -> StreamingResponse:
    def events():
        for index in range(3):
            yield f"data: chunk-{index}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")


@app.post("/orders")
def create_order(item: str, background_tasks: BackgroundTasks) -> dict[str, str]:
    background_tasks.add_task(write_log, f"订单已创建: {item}")
    return {"item": item, "status": "created"}


@app.get("/sent")
def list_sent() -> list[str]:
    return sent_messages


@app.get("/whoami")
def whoami(
    user_agent: Annotated[str | None, Header()] = None,
    session: Annotated[str | None, Cookie()] = None,
) -> dict[str, str | None]:
    return {"user_agent": user_agent, "session": session}


@app.websocket("/ws")
async def websocket_echo(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        while True:
            text = await websocket.receive_text()
            await websocket.send_text(f"echo: {text}")
    except WebSocketDisconnect:
        pass
