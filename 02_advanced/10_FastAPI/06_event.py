from fastapi import FastAPI

app = FastAPI(title='生命周期演示-on_event版')

# 模拟全局资源: 
db_conn = None
book_cache = {}


# ========== 启动钩子：服务启动前自动执行 ==========
@app.on_event('startup')
async def startup():
    global db_conn, book_cache
    print('[startup] 服务启动中 ...')
    # 模拟: 初始化数据库连接
    db_conn = '已连接'
    print(f'    -> 数据库连接: {db_conn}')

    # 模拟：预热缓存、加载图书数据
    book_cache = {1: 'Python编程', 2: 'FastAPI入门', 3: '机械臂控制'}
    print(f'    -> 图书缓存加载完成, 共 {len(book_cache)} 本')
    print('[startup] 启动完成 \n')


# ========== 关闭钩子：服务关闭前自动执行 ==========
@app.on_event('shutdown')
async def shutdown():
    global db_conn
    print('\n [shutdown] 服务关闭中')
    # 模拟: 关闭数据库连接，释放资源
    db_conn = '已断开'
    print(f"  → 数据库连接：{db_conn}")
    print("[shutdown] 资源释放完成 ")


# 测试接口
@app.get('/books/{book_id}')
async def get_book(book_id: int):
    return {'code': 200, 'data': book_cache.get(book_id), 'db_status':db_conn}




'''
from contextlib import asynccontextmanager

from fastapi import FastAPI

db_conn = None
book_cache = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # yield 之前：startup
    global db_conn, book_cache
    print("[startup] 服务启动中 ...")
    db_conn = "已连接"
    book_cache = {1: "Python编程", 2: "FastAPI入门", 3: "机械臂控制"}
    print(f"[startup] 缓存加载完成，共 {len(book_cache)} 本")

    try:
        yield
    finally:
        # yield 之后：shutdown
        print("[shutdown] 服务关闭中")
        db_conn = "已断开"
        print("[shutdown] 资源释放完成")


app = FastAPI(title="生命周期演示-lifespan版", lifespan=lifespan)


@app.get("/books/{book_id}")
async def get_book(book_id: int):
    return {"code": 200, "data": book_cache.get(book_id), "db_status": db_conn}
'''