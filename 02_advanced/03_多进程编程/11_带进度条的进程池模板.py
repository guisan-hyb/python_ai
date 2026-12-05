import multiprocessing
import time
import traceback
import logging
from multiprocessing.pool import Pool
from functools import partial
from tqdm import tqdm  # pip install tqdm

# ====================== 配置日志 ======================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [PID:%(process)d] - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ====================== 核心工具封装 ======================
def single_task_safe_wrapper(func, *args, **kwargs):
    """
    任务安全包装器：子进程内部执行
    """
    try:
        result = func(*args, **kwargs)
        return {'status': 'success', 'data': result, 'error': None}
    except Exception as e:
        return {
            'status': 'fail',
            'data': None,
            'error': str(e),
            'traceback': traceback.format_exc()
        }


def callback_success(task_result, pbar, result_queue):
    """
    🌟 核心：异步回调函数（主进程内部线程执行）
    """
    # 1. 更新进度条
    pbar.update(1)

    # 2. 处理结果
    status = task_result.get('status')
    if status == 'success':
        result_queue.put(task_result)
    else:
        logger.error(f"任务失败: {task_result['error']}\n{task_result['traceback']}")
        result_queue.put(task_result)


def callback_error(exception, pbar, result_queue):
    """
    兜底错误回调
    """
    pbar.update(1)  # 报错了也算进度走了一步
    logger.error(f"严重错误，包装器失效: {exception}")
    result_queue.put({'status': 'critical_fail', 'data': None, 'error': str(exception)})


# ====================== 池与调度管理 ======================
def batch_run_tasks_async(task_func, task_params_list, result_queue):
    core_count = multiprocessing.cpu_count()
    max_workers = max(1, core_count - 1)

    logger.info(f"启动进程池, 核心数: {core_count}, 分配进程数: {max_workers}")

    # 初始化进度条（总长度为任务数）
    pbar = tqdm(total=len(task_params_list), desc="任务进度", unit="个")

    # 使用 partial 将额外的参数（进度条、结果队列）绑定到回调函数上
    cb_success = partial(callback_success, pbar=pbar, result_queue=result_queue)
    cb_error = partial(callback_error, pbar=pbar, result_queue=result_queue)

    with Pool(processes=max_workers, maxtasksperchild=50) as pool:
        for params in task_params_list:
            if isinstance(params, (list, tuple)):
                args = (task_func, *params)
            else:
                args = (task_func, params)

            # 提交任务，传入绑定好参数的 partial 回调
            pool.apply_async(
                single_task_safe_wrapper,
                args=args,
                callback=cb_success,
                error_callback=cb_error
            )

        pool.close()
        pool.join()  # 阻塞等待所有任务和回调执行完毕

    pbar.close()  # 任务全做完后，关闭进度条


# ====================== 业务层 ======================
def heavy_calc(n):
    time.sleep(0.5)  # 为了看清进度条，统一稍微睡一下
    if n == 4:
        raise ValueError("模拟一个业务异常")
    return n * 100


# ====================== 入口 ======================
if __name__ == '__main__':
    manager = multiprocessing.Manager()
    result_queue = manager.Queue()

    # 生成 50 个任务
    task_params = list(range(1, 51))

    start_time = time.time()

    # 执行（传入 result_queue）
    batch_run_tasks_async(heavy_calc, task_params, result_queue)

    end_time = time.time()

    # 提取结果
    results = []
    while not result_queue.empty():
        results.append(result_queue.get())

    success_count = sum(1 for r in results if r['status'] == 'success')
    logger.info(f"✅ 执行完毕，耗时: {end_time - start_time:.2f}s")
    logger.info(f"共 {len(task_params)} 个任务，成功 {success_count}，失败 {len(task_params) - success_count}")

