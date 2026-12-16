import redis 
import time
import threading
import uuid

pool = redis.ConnectionPool(
    host = '127.0.0.1',
    port = 6379,
    db = 0,
    max_connections = 50,
    decode_responses = True,
    password = 'redis123456'
)

r = redis.Redis(connection_pool=pool)

# 键的过期与持久化
def set_expire_time():
    # 设置过期时间为6s
    r.set('session:user123','data',ex=6)
    # 设置过期时间为5000ms
    r.set('temp','value',px=5000)

    time.sleep(2)
    res = r.ttl('session:user123') # 查看剩余存活时间（秒）
    print(f'res: {res}')

    # 给已有的key设置60s过期时间
    r.expire('session:user123',60)
    res = r.ttl('session:user123')
    print(f'res:{res}')

    # 设置持久化，取消过期时间
    r.persist('session:user123')
    # 设置为持久化之后过期时间变为-1
    res = r.ttl('session:user123')
    print(f'res:{res}')



'''
事务（Pipeline）
Redis 事务保证命令批量执行，但不支持回滚
'''
def pipe_op():
    # 管道
    pipe = r.pipeline()
    pipe.set('key1','value1')
    pipe.set('key2','value2')
    pipe.set('counter',1)
    pipe.incr('counter')
    pipe.set('stock:1001', 5)
    results = pipe.execute()    
    print(results)

    # 事务操作
    with r.pipeline() as pipe:
        # 乐观锁
        while True:
            try:
                # 1.监视某个key,比如key表示的是一个库存
                pipe.watch('stock:1001')
                # 2. 读取当前库存(watch之后再读)
                current_stock = int(pipe.get('stock:1001') or 0)

                if current_stock > 0:
                    # 3. 开启事务
                    pipe.multi()
                    # 4. 事务内部命令，扣减库存
                    pipe.decr('stock:1001')
                    # 5. 提交事务
                    pipe.execute()
                    print('扣减成功')
                    break
                else:
                    print('库存不足')
                    pipe.unwatch()
                    break
            # 当我们执行管道操作时，其他线程或者进程已经对key修改了，
            # 就会报错
            except redis.WatchError:
                continue



# 发布/订阅（Pub/Sub）
def publisher():
    for i in range(5):
        r.publish('channel:news',f'消息{i}')
        print(f'发布: 消息{i}')

def subscriber():
    # 创建订阅者
    pubsub = r.pubsub()
    # 设置订阅者从哪里获取消息,订阅频道
    pubsub.subscribe('channel:news')

    for message in pubsub.listen():
        if message['type'] == 'message':
            print(f'收到: {message["data"]}')
            # 如果获取到第5条消息，说明消息获取结束
            if message['data'] == '消息4':
                pubsub.unsubscribe()
                break

def pub_sub_thread():
    threading.Thread(target=publisher).start()
    threading.Thread(target=subscriber).start()



'''
分布式锁
'''
def acquire_lock(lock_name, acquire_time = 10):
    '''
    获取分布式锁
    :param lock_name: 锁的名字
    :param acquire_time: 锁持有的时间
    :return: identifier or None
    '''
    # 生成唯一id
    identifier = str(uuid.uuid4())
    # 准备key
    lock_key = f'lock:{lock_name}'

    # 设置NX(不存在才设置) + EX(设置过期时间) 保证原子性
    if r.set(lock_key, identifier, nx=True, ex=acquire_time):
        return identifier

    # 其他线程/进程无法加锁
    return None

def release_lock(lock_name,identifier):
    '''
    释放分布式锁,(使用lua脚本保证原子性)
    :param lock_name: 锁的名字
    :param identifier: 之前加锁的value
    :return:  删除成功返回1，失败返回0
    '''
    lock_key = f'lock:{lock_name}'
    lua_script = f'''
        if redis.call("get", KEYS[1]) == ARGV[1] then
            return redis.call("del", KEYS[1])
        else
            return 0
        end
    '''
    return r.eval(lua_script,1,lock_key,identifier)

def use_dis_redis_lock():
    lock_id = acquire_lock('order:1001')
    if lock_id:
        try:
            print('获取锁成功，执行业务逻辑...')
            time.sleep(2)
        finally:
            release_lock('order:1001',lock_id)
            print('锁已经释放')
    else:
        print('获取锁失败')


if __name__ == '__main__':
    # set_expire_time()
    # pipe_op()
    # pub_sub_thread()
    use_dis_redis_lock()
    