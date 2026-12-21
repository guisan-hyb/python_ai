"""练习 09：APIRouter。

目标：
    1. 创建子路由。
    2. 使用统一前缀。
    3. 挂载到主应用。

验收：
    GET /stats          -> 404
    GET /admin/stats    -> {"users": 1}
    GET /admin/profile  -> {"name": "练习用户"}
"""

from fastapi import APIRouter, FastAPI

app = FastAPI(title="练习 09")

# TODO 1: 创建 admin_router，prefix="/admin"，tags=["admin"]
# TODO 2: 在 router 上注册 GET /stats
# TODO 3: 在 router 上注册 GET /profile
# TODO 4: app.include_router(admin_router)

# tags=['admin'] 只影响接口文档的分组，不影响路由地址、请求逻辑和鉴权
'''
/docs 里分组显示：不加 tags 时，接口默认归在 default 组；加了之后，Swagger UI 会把 /admin/stats、/admin/profile 收进一个叫 admin 的分组，接口多的时候更好找
'''
admin_router = APIRouter(prefix='/admin', tags=['admin'])

@admin_router.get('/stats')
def stats() -> dict[str, int]:
    return {'users': 1}

@admin_router.get('/profile')
def profile() -> dict[str, str]:
    return {'name': '练习用户'}

app.include_router(admin_router)


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)
    assert client.get("/stats").status_code == 404
    assert client.get("/admin/stats").json() == {"users": 1}
    assert client.get("/admin/profile").json() == {"name": "练习用户"}
    print("练习 09 通过")
