from fastapi import Depends, Header, HTTPException
from fastapi import FastAPI

# 定义依赖函数
async def get_token(authorization: str | None = Header(default=None)):
    if not authorization or authorization != 'Bearer test_token':
        raise HTTPException(status_code=401, detail='token无效')
    return authorization

# 创建应用
app = FastAPI(title='FastAPI_demo', version='1.0')

# 接口使用依赖 Depends
@app.get('/user/info')
async def user_info(token: str = Depends(get_token)):
    return {'msg': '访问成功', 'token': token}


