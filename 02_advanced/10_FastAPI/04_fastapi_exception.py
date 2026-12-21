from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

app = FastAPI()

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'], # 生产环境不要写*，填写前端域名 ["https://xxx.com"]
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# 自定义全局HTTP异常处理器
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={'code': exc.status_code, 'msg': exc.detail, 'data': None}
    )

# 捕获非预期的服务器异常
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={'code':500, 'msg': '服务器内部错误', 'data': None}
    )

@app.get('/error')
async def test_error():
    raise HTTPException(status_code=400, detail='业务异常')

