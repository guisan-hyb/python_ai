import time
from fastapi import FastAPI, Request

# 1. 创建 FastAPI 应用
app = FastAPI(title='中间件耗时统计演示')

# 2. 注册全局 HTTP 中间件：自动计算每个接口的处理耗时
@app.middleware('http')
async def add_process_time_header(request: Request, call_next):
    # 请求进来第一步：记录开始时间戳
    start_time = time.time()

    # 放行请求，交给后面的接口处理，等待返回响应
    response = await call_next(request)

    # 响应回来：计算整个请求的总耗时
    process_time = time.time() - start_time

    # 把耗时写入响应头（X-开头是行业约定的自定义响应头）
    response.headers['X-Process-Time'] = f'{process_time:.4f}'

    return response


# ---------------- 下面是业务接口 ----------------

# 接口1：快速查询图书列表（无额外延迟）
@app.get('/books', summary='查询图书列表')
async def get_book_list():
    return{
        'code': 200,
        'data': ['Python编程', 'FastAPI入门', '机器人学习导论']
    }


# 接口2：模拟慢查询（故意加延迟，模拟查数据库/控制机械臂的耗时操作）
@app.get('/books/{book_id}', summary='查询单本图书(模拟慢接口)')
async def get_book_detail(book_id: int):
    # 模拟数据库查询/硬件操作耗时：0.5秒
    time.sleep(0.5)
    return {
        'code':200,
        'data':{
            'id':book_id,
            'title': 'SO_ARM101',
            'price': '59.9'
        }
    }

