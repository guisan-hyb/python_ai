"""异步路由：async def 与 def 的区别、asyncio.sleep、线程池。

运行：
    uv run fastapi dev 03_web/01_FastAPI入门/06_async.py

结论：
- async def 里只能 await 异步库，不能写 time.sleep / 阻塞 IO。
- 普通 def 路由会被 FastAPI 放进线程池，阻塞代码放这里。
- 异步函数里必须调用阻塞库时，用 run_in_threadpool 包一层。
"""

import asyncio
import time

from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool

app = FastAPI(title="异步演示")


def blocking_io() -> str:
    time.sleep(0.01)
    return "线程池里的阻塞任务完成"


@app.get("/async")
async def async_route() -> dict[str, str]:
    await asyncio.sleep(0.01)
    return {"mode": "async"}


@app.get("/sync")
def sync_route() -> dict[str, str]:
    time.sleep(0.01)
    return {"mode": "sync-in-threadpool"}


@app.get("/threadpool")
async def threadpool_route() -> dict[str, str]:
    result = await run_in_threadpool(blocking_io)
    return {"mode": "run_in_threadpool", "result": result}


@app.get("/blocking-bad")
async def blocking_bad() -> dict[str, str]:
    total = sum(index * index for index in range(200_000))
    return {"mode": "cpu-blocking-in-event-loop", "checksum": str(total)}
