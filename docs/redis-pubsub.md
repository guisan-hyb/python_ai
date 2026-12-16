# Redis 发布/订阅（Pub/Sub）入门

> 环境：Redis 7.4-alpine（容器 `redis-practice`）、redis-py 8.2.1、Python 3.13，核对日期 2026-12-16。
> 配套阅读：[Redis 事务](./redis-transactions.md)、[Redis Lua](./redis-lua.md)、[练习代码](../02_advanced/08_redis操作/01_redis操作.py)。

## 1. 一句话理解

Redis Pub/Sub 是**服务端转发广播**：

- 发布者 `PUBLISH channel message` 把消息丢给频道。
- 当前订阅该频道的所有客户端会收到消息。
- 没有订阅者时消息直接丢弃；离线、断线、处理慢的订阅者都收不到补发。

它只保证“尽力送达一次”（at-most-once），不是可靠消息队列。

## 2. 最小模型

```text
publisher ── PUBLISH channel:news "消息0" ──▶ Redis
                                              │
                        ┌─────────────────────┼─────────────────────┐
                        ▼                     ▼                     ▼
                  subscriber A          subscriber B          subscriber C
```

- 频道是字符串，不需要提前创建。
- `PUBLISH` 返回**收到消息的订阅者数量**；返回 0 表示消息被丢弃。
- 订阅关系只存在于连接存活期间，连接断开即消失。
- 同一频道可以有多个订阅者，消息会分别推送给每个订阅者。

## 3. 你这段代码逐行拆解

```python
def publisher():
    for i in range(5):
        r.publish("channel:news", f"消息{i}")
        print(f"发布: 消息{i}")
```

- `r.publish` 是普通命令，走连接池，可以被多个线程共享。
- 返回值表示当时有多少订阅者收到，但原代码没有检查。

```python
def subscriber():
    pubsub = r.pubsub()
    pubsub.subscribe("channel:news")
```

- `r.pubsub()` 创建一个 `PubSub` 对象，它会占用一条**独立连接**。
- `subscribe` 立即发送 `SUBSCRIBE` 命令，但服务端确认会作为一条 `type=subscribe` 的消息出现在流里。
- `PubSub` 对象不适合多线程并发操作，一个订阅者线程/协程用一个对象。

```python
    for message in pubsub.listen():
        if message["type"] == "message":
```

- `listen()` 是阻塞生成器，只要还有订阅就持续等待。
- 第一条通常是订阅确认：

```python
{"type": "subscribe", "pattern": None, "channel": "channel:news", "data": 1}
```

- 所以要用 `type == "message"` 过滤掉订阅/退订事件。
- 你的连接开了 `decode_responses=True`，所以 `message["data"]` 是 `str`，不是 `bytes`。

```python
            if message["data"] == "消息4":
                pubsub.unsubscribe()
                break
```

- 收到约定消息后退订并跳出循环，这是这个 demo 的结束条件。
- 如果没有收到“消息4”，`listen()` 会一直阻塞，而非守护线程会让整个进程无法退出。
- 结束前没有 `close()`，连接要等对象释放才归还。

```python
def pub_sub_thread():
    threading.Thread(target=publisher).start()
    threading.Thread(target=subscriber).start()
```

- 两个线程同时启动，**没有保证订阅先于发布**。
- 实际运行复现了竞态：

```text
发布: 消息0 订阅者=0
收到: 消息1
发布: 消息1 订阅者=1
...
```

“消息0”在订阅生效前就发布了，直接被丢弃。若被丢的是“消息4”，订阅线程会永远等下去。

## 4. 修正版：先确认订阅，再开始发布

```python
import threading
import redis

pool = redis.ConnectionPool(
    host="127.0.0.1",
    port=6379,
    db=0,
    decode_responses=True,
    password="redis123456",
)
r = redis.Redis(connection_pool=pool)
ready = threading.Event()


def subscriber():
    pubsub = r.pubsub()
    pubsub.subscribe("channel:news")

    # 等到订阅确认，确保服务端已经记录这个订阅者
    while True:
        msg = pubsub.get_message(timeout=1.0)
        if msg and msg["type"] == "subscribe":
            print("订阅已确认:", msg)
            break
    ready.set()

    try:
        while True:
            msg = pubsub.get_message(
                ignore_subscribe_messages=True,
                timeout=1.0,
            )
            if msg is None:
                continue  # 本轮没有消息，可在这里处理退出信号
            print("收到:", msg["data"])
            if msg["data"] == "消息4":
                break
    finally:
        pubsub.unsubscribe("channel:news")
        pubsub.close()


def publisher():
    ready.wait(timeout=3)  # 最多等 3 秒，避免订阅线程异常时永久卡住
    for i in range(5):
        receivers = r.publish("channel:news", f"消息{i}")
        print(f"发布: 消息{i}，订阅者={receivers}")


sub_thread = threading.Thread(target=subscriber, daemon=True)
pub_thread = threading.Thread(target=publisher, daemon=True)
sub_thread.start()
pub_thread.start()
sub_thread.join(timeout=10)
pub_thread.join(timeout=10)
```

实测五条消息全部收到，且第一条消息的订阅者数为 1：

```text
订阅已确认: {'type': 'subscribe', 'pattern': None, 'channel': 'channel:news', 'data': 1}
收到: 消息0
发布: 消息0，订阅者=1
...
收到: 消息4
```

关键改动：

- 用“订阅确认消息”作为就绪信号，而不是盲等 `sleep`。
- 用 `get_message(timeout=...)` 代替无限阻塞的 `listen()`，方便设置退出条件。
- `finally` 中退订并 `close()`，确保连接归还。
- demo 线程设为 `daemon=True` 并 `join(timeout=...)`，避免异常时进程挂死。

## 5. 常用 API 与消息格式

```python
pubsub = r.pubsub()
pubsub.subscribe("channel:a", "channel:b")   # 订阅多个频道
pubsub.psubscribe("channel:*")               # 模式订阅
pubsub.unsubscribe("channel:a")              # 退订；不传参数表示全部
pubsub.punsubscribe("channel:*")

msg = pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
```

| 字段 | 含义 |
| --- | --- |
| `type` | `subscribe` / `unsubscribe` / `message` / `pmessage` |
| `channel` | 实际频道名 |
| `pattern` | 模式订阅时匹配的 pattern，普通订阅为 `None` |
| `data` | 消息内容，开启 `decode_responses` 后为 `str` |

模式订阅收到的是 `pmessage`，实测：

```python
pubsub.psubscribe("demo:news:*")
r.publish("demo:news:sports", "hello")

# {'type': 'pmessage', 'pattern': 'demo:news:*',
#  'channel': 'demo:news:sports', 'data': 'hello'}
```

其他实用方法：

- `pubsub.close()`：关闭并归还连接。
- `pubsub.ping()`：检查订阅连接是否健康。
- `pubsub.run_in_thread(sleep_time=0.001, daemon=True)`：让 redis-py 用后台线程消费消息，适合回调式订阅。
- `r.publish()` 返回 0 时应记录指标，而不是假设消息已送达。

## 6. 可靠性边界（后端最需要记住的部分）

- **不持久化**：消息只在转发瞬间存在，没有历史记录。
- **不重投**：订阅者断线期间的消息永久丢失，即使客户端随后重连并恢复订阅。
- **无 ACK**：发布者不知道谁处理成功，只拿到当时的订阅者数量。
- **无消费组**：多个订阅者都会收到同一条消息，不能像队列那样分摊消费。
- **慢消费者会被积压/断开**：超过 `client-output-buffer-limit pubsub` 限制时，Redis 会断开该客户端。
- **顺序**：同一连接内按 Redis 处理顺序推送，但不要把它当跨频道的全局顺序保证。
- **Cluster**：普通 Pub/Sub 会跨节点广播；高频场景可用 Redis 7 的 sharded pubsub（`SSUBSCRIBE` / `SPUBLISH`）。

因此 Pub/Sub 适合：

- 配置变更通知、缓存失效广播。
- 在线状态、聊天室广播、轻量事件通知。
- 允许丢消息、只要求“当前在线的人收到”的场景。

不适合：

- 订单、支付、任务分发等必须可靠消费的场景。
- 需要重放、积压、ACK、消费组的场景。

## 7. Pub/Sub 与 Stream 怎么选

| 能力 | Pub/Sub | Stream |
| --- | --- | --- |
| 投递语义 | at-most-once | 至少一次（配合 ACK） |
| 消息持久化 | 无 | 有，保留在 stream 中 |
| 离线补发 | 无 | 支持按 ID 读取 |
| ACK / 重试 | 无 | `XACK`、`XPENDING`、`CLAIM` |
| 消费组 | 无 | `XGROUP` / `XREADGROUP` |
| 积压查看 | 无 | `XLEN` / `XPENDING` |
| 使用复杂度 | 低 | 中 |
| 典型场景 | 广播通知 | 可靠队列、事件流 |

如果业务说“不能丢”，优先 Stream（或 Kafka 等专业消息系统），不要用 Pub/Sub 硬扛。

## 8. asyncio 写法

```python
import asyncio
import redis.asyncio as aioredis


async def main():
    r = aioredis.Redis(
        host="127.0.0.1",
        port=6379,
        db=0,
        password="redis123456",
        decode_responses=True,
    )
    pubsub = r.pubsub()
    await pubsub.subscribe("channel:news")

    while True:
        msg = await pubsub.get_message(
            ignore_subscribe_messages=True,
            timeout=1.0,
        )
        if msg is None:
            continue
        print("收到:", msg["data"])
        if msg["data"] == "消息4":
            break

    await pubsub.unsubscribe("channel:news")
    await pubsub.aclose()
    await r.aclose()


asyncio.run(main())
```

- 异步客户端的 `subscribe` 会等待命令响应，`await` 返回后订阅已经生效。
- `listen()` 在没有任何订阅时会立即结束，所以要先 `subscribe` 再消费。
- 关闭用 `await pubsub.aclose()`，不要混用同步客户端的 `close()`。

## 9. 生产实践清单

- **先订阅再发布**：用订阅确认、健康检查或 `ready` 事件做同步，不要依赖 `sleep` 猜时序。
- **监控发布结果**：`PUBLISH` 返回 0 往往是订阅端未启动或已断线。
- **一个订阅者一个 PubSub 对象**：不要在多个线程间共享同一个 `pubsub`。
- **设置可控的阻塞超时**：用 `get_message(timeout=...)`，让服务能响应退出信号。
- **显式关闭**：`unsubscribe` + `close()`，避免连接泄漏。
- **接受丢消息**：需要可靠消费就换 Stream，或在业务层做补偿。
- **消息体要小**：大对象先存 Redis key 或对象存储，Pub/Sub 只传 ID。

## 10. 小结

- Pub/Sub 是广播，不是队列；发布者不关心谁收到。
- 订阅必须先于发布，否则早期消息会被静默丢弃。
- `listen()` 会阻塞，`get_message(timeout=...)` 更适合可控退出。
- 断线重连期间的消息不会补发，可靠性要求高就用 Stream。
- 你的 demo 最大问题就是竞态和无退出兜底，修正版用订阅确认 + 超时解决。
