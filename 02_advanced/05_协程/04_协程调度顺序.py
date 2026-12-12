import asyncio


async def fetch_data():
    print('--> 1. 开始发起网络请求(模拟耗时2s)')
    # 假设这里是个真实的 await 网络请求：await aiohttp.get(...)
    result = await asyncio.sleep(2)

    print('--> 2.请求结束了, 拿到了数据, 继续往下走')
    return '我是数据'

async def other_task():
    print("      [线程没闲着] 我去执行 other_task 了")
    await asyncio.sleep(0.5)
    print("      [线程没闲着] other_task 执行完毕")

async def main():
    # 把两个任务同时扔进事件循环
    task1 = asyncio.create_task(fetch_data())
    print('A')
    task2 = asyncio.create_task(other_task())
    print('B')

    # create_task 只是创建对象入队，遇到 await 才真正触发内部代码
    await asyncio.gather(task1,task2)


print('C')
asyncio.run(main())
print('D')

