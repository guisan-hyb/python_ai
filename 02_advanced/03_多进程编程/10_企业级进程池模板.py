import multiprocessing
import time
import traceback
import logging
import os
from multiprocessing.pool import Pool


# ====================== 配置日志 ======================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [PID:%(process)d] - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# 全局结果收集器（利用 Manager 提供跨进程安全的队列）
def init_worker():
    """子进程初始化钩子（可选，用于忽略子进程的 Ctrl+C 等）"""
    pass


# ====================== 核心工具封装 ======================
def single_task_safe_wrapper(func,*args,**kwargs):
    """
    任务安全包装器：子进程内部执行，隔离异常，统一返回格式
    """
    try:
        result = func(*args,**kwargs)
        return {
            'status': 'success',
            'data': result,
            'error': None
        }
    except Exception as e:
        return {
            'status': 'fail',
            'data': None,
            'error': str(e),
            'traceback': traceback.format_exc()
        }

def callback_success(task_result):
    """
    🌟 核心：异步回调函数（谁先跑完，谁先触发）
    注意：此函数在【主进程】的某个内部线程中执行，不是在子进程中执行！
    """
    status = task_result.get('status')

    if status == 'success':
        # 在这里做你的业务落库、写入文件、更新UI等操作
        # logger.info(f"任务成功，拿到数据：{task_result['data']}")

        # 将结果放入结果队列（让主进程最后能收集到）
        result_queue.put(task_result)

    else:
        logger.error(f"任务失败: {task_result['error']}\n{task_result['traceback']}")
        result_queue.put(task_result)

def callback_error(exception):
    """
    兜底错误回调（防止包装器本身出 bug 导致静默失败）
    """
    logger.error(f"严重错误，包装器失效: {exception}")
    result_queue.put({'status': 'critical_fail', 'data': None, 'error': str(exception)})


# ====================== 池与调度管理 ======================
def batch_run_tasks_async(task_func,task_params_list):
    """
    批量异步执行任务（速度优先 + 回调处理）
    """
    core_count = multiprocessing.cpu_count()
    # 考虑到 CPU 密集型任务，进程数一般设为核数，或者核数+1
    max_workers = max(1, core_count - 1)

    logger.info(f'启动进程池, 核心数: {core_count}, 分配进程数: {max_workers}')

    # maxtasksperchild：防止内存泄漏，跑完一定数量任务后重启子进程
    with Pool(processes=max_workers, maxtasksperchild=50, initializer=init_worker) as pool:
        for params in task_params_list:
            # 参数适配（如果是元组/列表就解包，否则单参数）
            if isinstance(params, (list,tuple)):
                args = (task_func, *params)
            else:
                args = (task_func, params)

            # 提交任务, 绑定回调
            pool.apply_async(
                single_task_safe_wrapper,
                args = args,
                callback=callback_success,
                error_callback=callback_error
            )

        # 关闭池子，不再接受新任务
        pool.close()

        # 阻塞主进程，等待所有子进程执行完毕
        # （此时，各子进程一算完就会自动触发 callback_success 把结果存进队列）
        pool.join()

        # 注意：对于multiprocessing.Pool，在 with 块里 close() 和 join() 通常是必须写的！
        # 如果不写 close() 和 join(), Python 会自动调用 pool.__exit__()
        # 而multiprocessing.Pool 的 __exit__ 底层调用的是 self.terminate()


# ====================== 业务层 ======================

def heavy_calc(n):
    """模拟 CPU 密集型任务，耗时不同"""
    time.sleep(n % 3)  # 模拟耗时：有的快有的慢
    if n == 4:
        raise ValueError("模拟一个业务异常")
    return n * 100


# ====================== 入口 ======================
if __name__ == '__main__':
    # 使用 Manager 提供跨进程/线程安全的数据结构
    manager = multiprocessing.Manager()
    result_queue = manager.Queue()
    # 在代码中真正使用 result_queue 的，只有主进程内部的线程，真正的“子进程”根本没有碰过它, 所以不用传参
    # 如果想让在子进程运行的函数自己处理，则需要传参


    # 准备任务参数
    task_params = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

    start_time = time.time()

    # 执行（无需再去挨个 res.get()，回调自动处理）
    batch_run_tasks_async(heavy_calc, task_params)

    end_time = time.time()

    # 从队列中一次性提取所有结果
    results = []
    while not result_queue.empty():
        results.append(result_queue.get())

    # 统计与打印
    success_count = sum(1 for r in results if r['status'] == 'success')
    logger.info(f"✅ 执行完毕，耗时: {end_time - start_time:.2f}s")
    logger.info(f"共 {len(task_params)} 个任务，成功 {success_count}，失败 {len(task_params) - success_count}")

    for idx, item in enumerate(results):
        print(f"结果 {idx + 1}: status={item['status']}, data={item['data']}")

