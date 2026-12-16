# Redis 事务入门：MULTI/EXEC、WATCH 与 Lua

> 环境：Redis 7.4-alpine（容器 `redis-practice`）、redis-py 8.2.1、Python 3.13，核对日期 2026-12-16。
> 更广的数据库选型对比见 [database-comparison.md](./database-comparison.md)，配套练习见 [`01_redis操作.py`](../02_advanced/08_redis操作/01_redis操作.py)。

## 1. 一句话理解

Redis 事务的本质是 **命令批处理 + 乐观锁**，不是 SQL 那种带回滚的 ACID 事务。

- 它解决的是：一组命令连续执行，中间不被其他客户端的命令插队。
- 它不解决的是：执行到一半失败后的回滚、隔离级别、跨 key 的强一致。

## 2. 为什么需要事务

Redis 的命令处理是单线程串行的，**单条命令天然原子**。但“读—判断—写”是多条命令，中间存在空隙：

```text
客户端 A: GET stock -> 5
客户端 B: DECR stock -> 4
客户端 A: DECR stock -> 3      # A 以为是从 5 扣到 4，实际把 B 的扣减覆盖了语义
```

库存、余额这类场景，需要把“读取 + 判断 + 扣减”保护起来。Redis 提供两种方式：

- `WATCH` + `MULTI/EXEC`：乐观锁，冲突则重试。
- Lua 脚本：服务端原子执行，适合高频冲突场景。

## 3. 四条命令

| 命令 | 作用 |
| --- | --- |
| `MULTI` | 开启事务，后续命令进入队列，不立即执行 |
| `EXEC` | 按顺序执行队列中的命令，执行期间不插入其他客户端命令 |
| `DISCARD` | 放弃队列，退出事务状态 |
| `WATCH key [key ...]` | 监视 key，`EXEC` 前被修改则整个事务作废 |

一次典型交互：

```text
WATCH stock:1001
MULTI
DECR stock:1001
EXEC
```

状态要点：

- `WATCH` 在 `MULTI` 之前执行，是立即生效的。
- `EXEC` 无论成功还是因冲突失败，都会清除当前连接上的所有 `WATCH`。
- `WATCH` 是**连接级**状态：监视和提交必须走同一条连接；连接断开就丢监视。
- 被监视的 key 只要发生写操作（删除、过期、覆盖为相同值）都算“被修改”。

## 4. redis-py 的 pipeline：默认就是事务

```python
pipe = r.pipeline()          # 等价于 r.pipeline(transaction=True)
pipe.set("key1", "value1")
pipe.set("key2", "value2")
pipe.set("counter", 1)
pipe.incr("counter")
results = pipe.execute()
print(results)               # [True, True, True, 2]
```

命令在客户端先排队，`execute()` 时实际发送：

```text
MULTI
SET key1 value1
SET key2 value2
SET counter 1
INCR counter
EXEC
```

所以这段代码同时获得两个收益：

- 管道：所有命令一次网络往返（减少 RTT）。
- 事务：服务器端连续执行，不被其他客户端命令打断。

如果只想要批量发送、不需要原子性：

```python
pipe = r.pipeline(transaction=False)
```

| 写法 | 一次 RTT | 原子执行 |
| --- | --- | --- |
| `pipeline(transaction=False)` | 是 | 否 |
| `pipeline()` 默认 | 是 | 是（MULTI/EXEC） |

注意：排队阶段 `pipe.set(...)` 的返回值是管道对象本身，不是 `True`；真实结果在 `execute()` 返回的列表里，顺序与入队顺序一致。

## 5. WATCH 乐观锁逐行拆解

```python
with r.pipeline() as pipe:
    while True:
        try:
            # 1. 监视库存 key，立即生效
            pipe.watch("stock:1001")

            # 2. 读取当前库存。watching 状态下命令立即执行，返回真实值
            current_stock = int(pipe.get("stock:1001") or 0)

            if current_stock > 0:
                # 3. 进入排队模式，后续命令只入队
                pipe.multi()
                # 4. 扣减库存
                pipe.decr("stock:1001")
                # 5. 提交。若被监视的 key 已变化，EXEC 返回 nil，抛 WatchError
                pipe.execute()
                print("扣减成功")
                break
            else:
                print("库存不足")
                pipe.unwatch()
                break
        except redis.WatchError:
            # 6. 冲突：整套“读—算—写”重来，而不是只重试 DECR
            continue
```

几个容易误解的点：

- `with r.pipeline() as pipe:` 会固定一条连接，退出时自动 `UNWATCH`、清空队列并归还连接。
- `pipe.get(...)` 在 `watch` 之后、`multi()` 之前是**立即执行**的，否则无法拿到库存做判断。
- `WATCH` 不是锁，不阻塞任何人；它只保证“提交时发现冲突就整单放弃”。
- 冲突后 `execute()` 内部会重置管道状态，所以可以直接在同一个 `pipe` 上重新 `watch`。
- 库存不足的分支 `unwatch()` 是显式清理，`with` 退出也会兜底。

## 6. 实测冲突过程

两个独立连接：A 监视并读到 5，B 在 A 提交前扣到 4。

```text
初始库存: 5
A 监视后读到库存: 5
B 在 A 提交前扣减，当前库存: 4
捕获 WatchError：WATCH 的 key 被改过，本次事务整体未执行
冲突后库存仍是: 4
重试读到库存: 4
重试提交结果: [3]
最终库存: 3
```

关键点：冲突时 A 的 `DECR` 没有执行，库存停在 B 写入的 4，而不是被扣成 3。重试基于最新值扣减，因此没有超卖。

## 7. 语义边界

- **没有回滚**：`MULTI` 队列里某条命令运行时出错，不会撤销已执行的命令。例如第二条是类型错误，第一条照样生效。
- **入队阶段错误会整体拒绝**：命令本身不合法时，`EXEC` 返回 `EXECABORT`，整个队列都不执行。
- **没有隔离级别**：`MULTI` 之前的读不受保护，其他客户端随时可以修改；一致性靠 `WATCH` 在提交时检测。
- **冲突检测是 key 级**：监视的是 key 的修改，不是 value 是否变化。
- **连接级作用域**：`WATCH` 不能跨连接；连接异常时 redis-py 会抛 `WatchError` 让业务重试。
- **Cluster 限制**：`WATCH` 的 key 必须位于同一节点（同一 hash slot），涉及多 key 时可用 hash tag。
- **不保证持久化**：事务的原子性和 AOF 落盘是两件事，`appendfsync everysec` 仍可能丢约 1 秒数据。

## 8. Redis 与 MySQL 事务对比

| 维度 | MySQL（InnoDB） | Redis |
| --- | --- | --- |
| 开启 / 提交 / 回滚 | `BEGIN` / `COMMIT` / `ROLLBACK` | `MULTI` / `EXEC` / `DISCARD`，无回滚 |
| 原子性 | 失败可回滚到事务前 | 命令不插队执行，但运行时错误不回滚 |
| 隔离级别 | READ UNCOMMITTED ~ SERIALIZABLE | 没有隔离级别概念 |
| 冲突处理 | 行锁、间隙锁、MVCC，冲突时阻塞或报错 | `WATCH` 乐观锁，冲突时整单放弃并由客户端重试 |
| 锁 | 悲观锁为主，锁粒度细 | 无内置事务锁；分布式锁需 `SET NX PX` 等方案 |
| 一致性范围 | 多表、多行强一致 | 单 key 命令原子；多 key 一致性需 Lua 或业务补偿 |
| 错误语义 | 语句错误可回滚整个事务 | 入队错误整体拒绝；运行时错误只影响该条 |
| 持久化 | redo/undo log，崩溃恢复 | RDB/AOF，异步持久化，可能丢数据 |
| 典型用途 | 业务主库、复杂约束 | 缓存、计数、库存、排行榜、轻量原子逻辑 |

结论：Redis 事务更像“批处理 + CAS”，不能拿它替代关系型数据库事务。需要多表强一致和回滚时，主库仍然是 MySQL/PostgreSQL。

## 9. Lua 原子脚本方案

`WATCH` 的代价是冲突时整套重试，高并发库存场景容易空转。Lua 脚本在 Redis 服务端一次执行完，中间不插入其他命令，天然满足“读—判断—写”的原子性。

```lua
local stock = tonumber(redis.call('GET', KEYS[1]) or '0')
if stock <= 0 then
    return -1
end
redis.call('DECR', KEYS[1])
return stock - 1
```

Python 调用：

```python
SCRIPT = """
local stock = tonumber(redis.call('GET', KEYS[1]) or '0')
if stock <= 0 then
    return -1
end
redis.call('DECR', KEYS[1])
return stock - 1
"""

# 返回剩余库存；-1 表示库存不足
remaining = r.eval(SCRIPT, 1, "stock:1001")
```

实测（库存 5 → 扣减成功返回 4；库存 0 → 返回 -1）：

```text
result: 4
empty: -1
```

使用要点：

- `KEYS[1]` 传 key，`ARGV[n]` 传参数，避免把变量拼进脚本文本。
- 脚本中不要写长循环或重计算，Lua 执行期间会阻塞其他命令。
- 脚本要确定性，避免随机数和依赖当前时间的逻辑。
- 高频调用用 `register_script` 缓存 SHA，走 `EVALSHA`，减少脚本传输。
- Cluster 下脚本访问的 key 必须在同一 slot，可用 `{stock}` 这类 hash tag。

选型建议：

- 冲突概率低、逻辑需要读后判断：`WATCH` + 重试，代码直白。
- 冲突概率高、逻辑固定：Lua 脚本，避免重试风暴。
- 跨多个系统、需要强一致：回到数据库事务或引入分布式锁，并明确降级策略。

## 10. 小结

- `pipeline()` 默认 `transaction=True`，批量发送和原子执行是同时发生的。
- `WATCH` 是乐观锁：不阻塞别人，提交时发现 key 变过就整单放弃。
- Redis 事务没有回滚和隔离级别，别按 SQL 事务的直觉使用。
- 高并发扣减优先 Lua；`WATCH` 更适合低频冲突的读改写。
- 原子性不等于持久性，Redis 通常不作为唯一事实来源。
