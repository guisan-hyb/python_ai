# Redis 分布式锁入门：唯一 ID、TTL 与安全释放

> 环境：Redis 7.4-alpine（容器 `redis-practice`）、redis-py 8.2.1、Python 3.13，核对日期 2026-12-16。
> 配套阅读：[Redis 事务](./redis-transactions.md)、[Redis Lua](./redis-lua.md)、[练习代码](../02_advanced/08_redis操作/02_redis进阶操作.py)。

## 1. 分布式锁要解决什么

多进程、多机器同时操作同一份资源时，进程内的 `threading.Lock` 管不到别的机器。需要一个所有参与者都能访问的“公共开关”：

- 同一时刻只允许一个持有者进入临界区。
- 持有者崩溃后，锁能自动失效，不能永久卡死。
- 锁过期后，旧持有者不能误删新持有者的锁。

Redis 适合做这件事，因为 `SET key value NX EX ttl` 是单条原子命令。

## 2. 三个核心动作

```text
加锁：SET lock:order:1001 <唯一ID> NX EX 10
续期：GET 比对唯一ID，相同才 EXPIRE
释放：GET 比对唯一ID，相同才 DEL（用 Lua 保证原子）
```

- `NX`：key 不存在才设置，保证互斥。
- `EX`：设置过期时间，避免持有者崩溃后死锁。
- 唯一 ID：证明“这把锁是我的”，释放和续期时必须校验。

## 3. 为什么必须配置唯一 ID

唯一 ID 是**持有者的身份凭证**。没有它，释放锁就退化成“直接把 key 删掉”，会在锁过期后误删别人的锁。

### 3.1 一个真实的误删时间线

假设 A 的锁 TTL 是 1 秒，但业务执行了 2 秒：

| 时间 | 事件 | Redis 中的锁 |
| --- | --- | --- |
| t=0 | A 加锁成功，value=`owner-A` | `owner-A`，TTL 1s |
| t=1 | A 还在执行，锁自动过期 | 无 |
| t=1.2 | B 加锁成功，value=`owner-B` | `owner-B`，TTL 5s |
| t=2 | A 执行完，直接 `DEL` | **B 的锁被 A 删掉** |

从此 B 以为自己还持锁，C 却能再次加锁，互斥被破坏。

### 3.2 实测对比

```text
A 加锁: True
A 的锁已过期: None
B 加锁: True
A 直接 DEL: 1
B 的锁还在吗: None          # 被 A 误删

A 安全释放: 0
B 的锁还在吗: owner-B       # Lua 校验后拒绝删除
```

所以释放脚本必须先比较 value：

```lua
if redis.call("get", KEYS[1]) == ARGV[1] then
    return redis.call("del", KEYS[1])
else
    return 0
end
```

### 3.3 唯一 ID 的使用纪律

- 在**加锁时生成一次**，例如 `str(uuid.uuid4())`，并保存在局部变量里。
- 释放、续期都传同一个 ID；**不要在释放时重新生成**，否则永远匹配不上。
- ID 不是密码，不需要保密，但必须每次加锁都不同。
- 重复释放第二次会返回 0，这是正常且幂等的结果。

## 4. 你这段代码逐行拆解

### 4.1 加锁

```python
identifier = str(uuid.uuid4())
lock_key = f"lock:{lock_name}"

if r.set(lock_key, identifier, nx=True, ex=acquire_time):
    return identifier
return None
```

- `SET NX EX` 是原子的，不会出现“设置成功但过期没设上”的中间状态。
- 不要拆成 `SETNX` + `EXPIRE` 两条命令：进程若在两条命令之间崩溃，锁就永不过期。
- 成功返回唯一 ID，失败返回 `None`，调用方据此决定是否执行业务。
- 参数名 `acquire_time` 实际表示 **TTL（锁持有时间）**，不是“等待获取锁的时间”。命名建议改成 `ttl` 或 `ttl_seconds`，避免误解。
- 当前实现只尝试一次，拿不到锁立刻返回，没有重试。

### 4.2 释放锁

```python
lua_script = f'''
    if redis.call("get", KEYS[1]) == ARGV[1] then
        return redis.call("del", KEYS[1])
    else
        return 0
    end
'''
return r.eval(lua_script, 1, lock_key, identifier)
```

- “比较 value + 删除”必须是原子操作，所以要用 Lua；拆成 `GET` 再 `DEL` 仍然有竞态。
- `KEYS[1]` 是锁 key，`ARGV[1]` 是持有者 ID，不要拼接字符串。
- 返回 1 表示删除成功；返回 0 表示锁已过期或已不属于自己。
- 脚本是固定内容，可以用 `r.register_script(lua_script)` 缓存，避免每次传脚本。

### 4.3 使用方式

```python
lock_id = acquire_lock("order:1001")
if lock_id:
    try:
        print("获取锁成功，执行业务逻辑...")
        time.sleep(2)
    finally:
        release_lock("order:1001", lock_id)
        print("锁已经释放")
else:
    print("获取锁失败")
```

- `try/finally` 保证异常时也会尝试释放，这是正确习惯。
- 但 `release_lock` 的返回值没有检查；生产里应记录 0 的情况，便于发现“业务超时导致锁已过期”。
- 业务必须明显短于 TTL。示例 TTL=10 秒、业务 2 秒是安全的；真实业务要按 P99 时长留足余量。

## 5. 锁过期了怎么办

TTL 只能防死锁，不能保证业务一定在 TTL 内完成。超过 TTL 后会出现两个“自认为持有锁”的进程：

- 唯一 ID + Lua 只能保证**不误删别人的锁**。
- 不能保证**同一时刻只有一个进程在执行**。

常见处理：

### 5.1 自动续期（watchdog）

后台线程定期把 TTL 续上，但必须校验持有者身份：

```lua
if redis.call('GET', KEYS[1]) == ARGV[1] then
    return redis.call('EXPIRE', KEYS[1], ARGV[2])
end
return 0
```

```python
def start_renewer(lock_key, identifier, ttl, stop_event):
    def loop():
        while not stop_event.wait(ttl / 3):
            renewed = r.eval(RENEW_SCRIPT, 1, lock_key, identifier, ttl)
            if not renewed:
                break  # 锁已不属于自己，停止续期

    thread = threading.Thread(target=loop, daemon=True)
    thread.start()
    return thread
```

实测：持有者 ID 匹配返回 1，TTL 被续到 30 秒；ID 不匹配返回 0，TTL 不变。

注意事项：

- 续期线程要随业务结束停止，否则会一直占资源。
- 进程被长时间暂停、网络分区超过 TTL 时，续期也救不了。
- 续期成功不代表业务一定安全，仍需配合幂等和 fencing token。

### 5.2 fencing token（严格正确性）

每次加锁生成单调递增的版本号，下游存储只接受版本号不小于当前值的写请求。即使旧持有者在锁过期后继续写，也会被下游拒绝。

这需要存储层配合，比单纯 Redis 锁复杂；金融级强一致场景应评估数据库唯一约束、乐观锁或专业协调服务。

## 6. 获取锁失败要重试

当前 `acquire_lock` 是“一次尝试”。如果希望最多等待一段时间：

```python
def acquire_lock(lock_name, ttl=10, wait_timeout=3):
    identifier = str(uuid.uuid4())
    lock_key = f"lock:{lock_name}"
    deadline = time.monotonic() + wait_timeout

    while True:
        if r.set(lock_key, identifier, nx=True, ex=ttl):
            return identifier
        if time.monotonic() >= deadline:
            return None
        time.sleep(random.uniform(0.05, 0.15))
```

- `ttl` 和 `wait_timeout` 要分开：一个是锁活多久，一个是最多等多久。
- 加随机退避，避免大量进程同一时刻反复撞锁。
- Redis 连接异常应向上抛出，不要和“锁被占用”混为一谈。
- 重试次数、等待时长要打点监控。

## 7. 生产边界

- **单实例故障切换会丢锁**：主从异步复制下，master 宕机时锁可能还没同步到 replica，新 master 上锁不存在，两个客户端可能同时持锁。
- **Redlock 不是银弹**：向多个独立 master 加锁取多数派，能降低单点风险，但仍依赖时钟和进程暂停假设；严格正确性需要 fencing token。
- **Cluster**：单 key 的 `SET NX EX` 可以正常工作；多实例 Redlock 与 Cluster 不是一回事。
- **锁粒度**：按业务资源命名，例如 `lock:order:1001`，不要用一把全局大锁。
- **临界区要短**：锁内不要做慢查询、远程调用重试、批量导出。
- **优先数据库约束**：唯一索引、乐观锁能解决的问题，不必引入分布式锁。
- **不可重入**：同一进程再次获取同一把锁会失败；需要重入就自己维护 owner + 计数，复杂度会上升。
- **释放失败要告警**：网络异常可能导致锁残留到 TTL；记录日志并监控。

## 8. redis-py 自带的 Lock

不必每次手写，redis-py 已实现同样的 token + Lua 逻辑：

```python
lock = r.lock("lock:order:1001", timeout=10, blocking_timeout=3)

if lock.acquire(blocking=True):
    try:
        print("拿到锁")
    finally:
        lock.release()

# 或使用上下文管理器
with r.lock("lock:order:1001", timeout=10, blocking_timeout=3):
    print("自动加锁/释放")
```

验证过的行为：

```text
acquire: True
owned: True locked: True
extend: True
after release locked: False
inside ctx, locked: True
after ctx locked: None
```

要点：

- `timeout` 是锁的 TTL，默认 `None` 表示永不过期，生产必须显式设置。
- `blocking_timeout` 是等待获取锁的上限，超时返回 `False`。
- 内置 `thread_local=True`，token 按线程隔离；跨线程释放需要谨慎设置。
- 支持 `locked()`、`owned()`、`extend()`、`LockNotOwnedError`。
- 底层仍是 `SET NX PX` + Lua 比较删除。

## 9. 生产检查清单

- 加锁用一条 `SET NX EX/PX`，不要拆命令。
- 每次加锁生成唯一 ID，释放/续期复用同一个 ID。
- 释放和续期都用 Lua 做“比较后操作”。
- TTL 按业务 P99 留余量，长任务开启续期。
- 获取失败要有等待上限和随机退避。
- 释放返回 0 要记录，可能意味着业务超时或锁已被接管。
- 监控锁等待时间、获取失败率、续期失败次数。
- 接受单实例故障切换的边界，强一致场景引入 fencing token 或换协调服务。

## 10. 小结

- 唯一 ID 是锁的“所有权凭证”，没有它就无法安全地区分“我的锁”和“别人的锁”。
- `SET NX EX` 解决互斥与死锁，Lua 比较删除解决误删，续期解决长业务。
- 锁过期后的并发执行问题，唯一 ID 解决不了，需要 fencing token 或业务幂等。
- 入门用你这段代码足够；生产优先用 `redis.lock()`，并明确接受 Redis 锁的一致性边界。
