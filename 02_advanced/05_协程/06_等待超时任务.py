import asyncio
import time

async def long_work(name):
    await asyncio.sleep(2)
    return f'{name}任务执行完成'

async def main():
    try:
        start = time.time()
        # 本质上如果wait_for等待的是协程对象而不是task，就会按照串行执行
        # 最多等待3s,超时抛出TimeError
        res = await asyncio.wait_for(long_work('A'), timeout=3)
        print('res: ', res)
        res2 = await asyncio.wait_for(long_work('B'), timeout=3)
        print('res2: ', res2)
    except asyncio.TimeoutError:
        print('任务执行超时, 强制终止')
    finally:
        end = time.time()
        print(f'程序总耗时{end-start}s')

if __name__ == '__main__':
    asyncio.run(main())


'''

改为真正“并发”：
async def main():
    try:
        start = time.time()
        
        # 提前变成 Task，扔进事件循环，A 和 B 此时已经在后台并发了！
        task_a = asyncio.create_task(long_work('A'))
        task_b = asyncio.create_task(long_work('B'))
        
        # 这里 await 只是一个“等结果”的动作，不会影响它们已经在并发的事实
        res = await asyncio.wait_for(task_a, timeout=3)
        print('res: ', res)
        res2 = await asyncio.wait_for(task_b, timeout=3)
        print('res2: ', res2)
        
    except asyncio.TimeoutError:
        ...

'''


'''
async def main():
    try:
        start = time.time()
        
        # gather 会自动把协程包装成 Task，并让它们并发执行
        # 而且它会帮你收集所有的结果
        results = await asyncio.gather(
            asyncio.wait_for(long_work('A'), timeout=3),
            asyncio.wait_for(long_work('B'), timeout=3)
        )
        print('所有结果: ', results)
        
    except asyncio.TimeoutError:
        ...
'''