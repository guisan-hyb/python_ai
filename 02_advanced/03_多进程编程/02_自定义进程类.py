'''
演示如何自定义进程类
'''

import multiprocessing
import time

class MyProcess(multiprocessing.Process):
    def __init__(self, name, delayed):
        super().__init__(name=name)
        self.name = name
        self.delayed = delayed

    def run(self):
        # 进程启动要执行的逻辑
        print(f'自定义进程 {self.name} 启动 PID: {self.pid}')
        time.sleep(self.delayed)
        print(f'自定义进程 {self.name} 结束')

if __name__ == '__main__':
    p = MyProcess('guisan', 2)
    p.start()
    p.join()
    print('主线程结束')

