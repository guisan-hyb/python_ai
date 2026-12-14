import asyncio

async def error_task():
    await asyncio.sleep(1)
    raise ValueError('协程内部业务报错')

async def task(name, delay):
    await asyncio.sleep(delay)
    return f'{name} 执行结果'

async def main():
    results = await asyncio.gather(
        task('正常任务1', 1),
        error_task(),
        return_exceptions=True
    )

    print(results)

if __name__ == '__main__':
    asyncio.run(main())

