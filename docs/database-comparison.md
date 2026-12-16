# 数据库对比辨析：MySQL、PostgreSQL、SQLite、Redis、MongoDB 及常用扩展

本文面向后端、全栈与 AI Agent 开发，横向对比五类最常见的数据库，并把分析型、搜索型、时序型、图数据库和向量库放在「扩展选型」里速览。

**阅读方式**：先看第 1、2 节的结论和总表，再按需跳到单个数据库的深度章节；第 12、13 节是可直接拿去做技术选型的矩阵和决策树。

**核对说明**：行为描述以 MySQL 8.x、PostgreSQL 16+、Redis 7.x、SQLite 3.40+、MongoDB 6.x 及之后的主流版本为准（核对日期：2026-12-16）。数据库迭代很快，具体语法和默认值请以官方文档为准；本文不引用性能数字，避免把特定机器上的基准当成结论。

**目录**

1. 先给结论：它们不是同一类东西
2. 核心对比总表
3. MySQL
4. PostgreSQL
5. SQLite
6. Redis
7. MongoDB
8. 横向专题：事务、并发、索引、扩展性、许可
9. 同一个需求，五种库怎么写
10. 其他常用数据库速览
11. AI Agent 场景：向量库与记忆存储
12. 场景选型矩阵
13. 选型决策树
14. Python 生态速查
15. 常见误区 FAQ
16. 学习与练习路径

## 1. 先给结论：它们不是同一类东西

这五个名字经常被并列，但职责差别很大：

| 数据库 | 一句话定位 | 最像什么 |
| --- | --- | --- |
| MySQL | 成熟、生态最大的开源关系型数据库，OLTP 业务主库的默认答案之一 | 事务型账本 |
| PostgreSQL | 功能最全的开源关系型数据库，SQL、JSON、GIS、向量都能在一套系统里做 | 可扩展的瑞士军刀 |
| SQLite | 嵌入式数据库，一个文件就是一个库，零运维 | 应用内的本地文件 |
| Redis | 内存数据结构服务器，主打低延迟缓存、计数、排行榜、会话 | 内存里的工具箱 |
| MongoDB | 文档数据库，以 BSON 文档和灵活 schema 存半结构化数据 | 可查询的 JSON 仓库 |

一句话选型：

- **业务主库、强事务、团队熟悉 MySQL** → MySQL。
- **复杂查询、JSONB、地理信息、扩展生态、向量检索** → PostgreSQL。
- **本地工具、桌面/移动端、单机服务、测试环境** → SQLite。
- **缓存、会话、限流、排行榜、轻量队列** → Redis（通常不作为唯一数据源）。
- **schema 频繁变化、文档型数据、内容/日志/配置类数据** → MongoDB。

> 关键认知：Redis 和 MongoDB 不能简单替代关系型主库；SQLite 也不是「小号 MySQL」，它的并发模型完全不同。选型先看**一致性要求、并发写入量和运维形态**，再看语法偏好。

## 2. 核心对比总表

| 维度 | MySQL | PostgreSQL | SQLite | Redis | MongoDB |
| --- | --- | --- | --- | --- | --- |
| 类型 | 关系型（SQL） | 关系型（SQL） | 嵌入式关系型 | 键值 / 数据结构 | 文档型（NoSQL） |
| 数据模型 | 表、行、列，强 schema | 表、行、列，强 schema + 丰富类型 | 表、行、列，弱类型（可用 STRICT） | key → string/list/hash/set/zset/stream 等 | collection → BSON 文档 |
| 部署形态 | 客户端/服务器 | 客户端/服务器 | 进程内嵌，单文件 | 客户端/服务器（内存为主） | 客户端/服务器 |
| 事务 | 完整 ACID（InnoDB） | 完整 ACID | 单库 ACID，写串行 | 无回滚事务，仅命令批处理原子性 | 单文档原子；多文档事务需副本集/分片 |
| 默认隔离级别 | REPEATABLE READ | READ COMMITTED | 串行化（单写者） | 无隔离级别概念 | 快照隔离（事务内） |
| 二级索引 | B+Tree、全文、空间 | B-tree/GIN/GiST/BRIN/哈希，支持部分索引 | B-tree，FTS5 全文扩展 | 无传统二级索引（RediSearch 模块补充） | B-tree、复合、文本、地理、通配 |
| 水平扩展 | 读写分离 + 分库分表中间件 | 流复制 + 分区 + Citus 等扩展 | 单机；靠 libSQL/Turso 等方案 | Cluster 分片（16384 slot） | 原生分片（mongos） |
| 典型角色 | OLTP 主库 | OLTP + 复杂分析 + 扩展能力 | 本地存储、边缘、测试 | 缓存/会话/计数/排行榜 | 文档、内容、日志、灵活 schema |
| 运维成本 | 中 | 中（需要理解 VACUUM/WAL） | 极低 | 低到中（内存与持久化策略） | 中（副本集/分片） |
| 学习曲线 | 平缓 | 较陡但回报高 | 极低 | 低（数据结构语义要记） | 低（建模思想要转） |
| 许可 | GPLv2 + 商业授权 | PostgreSQL License（类 BSD） | Public Domain | 7.2 前 BSD-3；7.4 起 RSALv2/SSPLv1 | SSPL + 商业授权 |

## 3. MySQL：业务主库的稳妥选择

### 3.1 核心机制

- **存储引擎**：默认 InnoDB，支持事务、行级锁、MVCC、崩溃恢复；MyISAM 已不适合作为新项目选择。
- **日志体系**：redo log（崩溃恢复）、undo log（MVCC 与回滚）、binlog（复制与审计/CDC）。三者职责不同，排查问题时不要混为一谈。
- **隔离级别**：默认 REPEATABLE READ。快照读依赖 undo log 构造一致性视图，锁定读通过 next-key lock（记录锁 + 间隙锁）规避大部分幻读；但同一事务里混用快照读与锁定读时仍可能出现语义上的不一致。
- **复制**：异步复制最常用，半同步复制可降低主库宕机丢数据风险；Group Replication 提供多主/单主的高可用方案。
- **JSON**：8.0 提供 JSON 类型和函数，可用生成列 + 索引加速特定路径查询，但没有 PostgreSQL JSONB 那样的通用倒排索引能力。

### 3.2 优势

- 生态最成熟：云厂商托管、监控、备份、分库分表中间件（Vitess、ShardingSphere）都最全。
- 运维人才多，招聘和交接成本低。
- 主从复制、读写分离方案成熟，适合读多写少的互联网业务。
- 8.0 后窗口函数、CTE、原子 DDL 等能力补齐，日常分析查询够用。

### 3.3 典型坑

- **自增主键不等于连续**：回滚、批量插入、主从切换都会造成空洞，不要用它做业务序号。
- **大事务**：长事务会撑大 undo、阻塞 purge、放大主从延迟。
- **隐式类型转换**：字符串列传数字、字符集不一致会让索引失效。
- **分页深翻**：`LIMIT 100000, 20` 越翻越慢，应改为基于游标/主键的 keyset 分页。
- **DDL**：大表加索引/改字段仍可能锁表或造成复制延迟，优先用在线 DDL 工具评估。

### 3.4 Python 最小示例

```bash
uv add pymysql
```

```python
import pymysql

conn = pymysql.connect(
    host="127.0.0.1",
    port=3306,
    user="root",
    password="root123456",
    database="practice",
    charset="utf8mb4",
    autocommit=False,
)

try:
    with conn.cursor() as cur:
        cur.execute(
            "CREATE TABLE IF NOT EXISTS demo_user ("
            "id BIGINT PRIMARY KEY AUTO_INCREMENT, "
            "name VARCHAR(64) NOT NULL, "
            "profile JSON NULL)"
        )
        cur.execute(
            "INSERT INTO demo_user (name, profile) VALUES (%s, %s)",
            ("alice", '{"city": "Beijing", "tags": ["vip"]}'),
        )
    conn.commit()

    with conn.cursor() as cur:
        cur.execute("SELECT id, name, profile FROM demo_user WHERE name = %s", ("alice",))
        print(cur.fetchall())
finally:
    conn.close()
```

要点：PyMySQL 的参数占位符是 `%s`；连接默认不自动提交，事务边界要自己控制。

## 4. PostgreSQL：功能最全的开源关系型数据库

### 4.1 核心机制

- **MVCC + WAL**：读写基本不互相阻塞；更新产生 dead tuple，由 autovacuum 回收。长事务和长连接会拖住清理，造成表膨胀。
- **默认隔离级别**：READ COMMITTED；REPEATABLE READ 实际是快照隔离，能避免不可重复读和幻读，但可能出现写冲突；SERIALIZABLE 使用 SSI，冲突时需应用层重试。
- **类型系统**：JSONB、数组、范围、枚举、UUID、INET、全文检索类型等原生支持；JSONB 可建 GIN 索引，适合半结构化字段。
- **扩展生态**：pgvector（向量）、PostGIS（地理）、pg_trgm（模糊匹配）、TimescaleDB（时序）、Citus（分布式）都建立在同一套扩展机制上。
- **索引能力**：B-tree、Hash、GIN、GiST、SP-GiST、BRIN；支持部分索引、表达式索引、覆盖索引（INCLUDE）。

### 4.2 优势

- 一套数据库覆盖 OLTP、复杂报表、JSON、地理、向量检索，减少多套存储的运维成本。
- SQL 标准遵循度高，CTE、窗口函数、LATERAL、聚合能力完整。
- 扩展机制让「加能力」不必「换数据库」。
- 复制、PITR、逻辑复制、分区表方案成熟。

### 4.3 典型坑

- **VACUUM 必须理解**：大量 UPDATE/DELETE 后不清理会膨胀；监控 `pg_stat_user_tables` 的 dead tuple 和 last autovacuum。
- **连接数成本高**：每个连接是独立进程，高并发短连接场景必须上连接池（PgBouncer 或应用侧池）。
- **长事务危害大**：会阻止 vacuum 回收，导致膨胀和性能下降。
- **JSONB 不是万能**：高频更新的超大 JSON 文档会放大写放大，热字段仍应拆列。
- **默认参数偏保守**：shared_buffers、work_mem 等需要按机器调整。

### 4.4 Python 最小示例

```bash
uv add "psycopg[binary]"
```

```python
import psycopg

with psycopg.connect("postgresql://postgres:postgres@127.0.0.1:5432/practice") as conn:
    with conn.cursor() as cur:
        cur.execute(
            "CREATE TABLE IF NOT EXISTS demo_user ("
            "id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, "
            "name TEXT NOT NULL, "
            "profile JSONB NOT NULL DEFAULT '{}'::jsonb)"
        )
        cur.execute(
            "INSERT INTO demo_user (name, profile) VALUES (%s, %s) "
            "ON CONFLICT DO NOTHING",
            ("alice", '{"city": "Beijing", "tags": ["vip"]}'),
        )
    conn.commit()

    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, name FROM demo_user WHERE profile @> %s",
            ('{"tags": ["vip"]}',),
        )
        print(cur.fetchall())
```

要点：推荐 psycopg 3（同步/异步同一套 API）；`JSONB @>` 配合 GIN 索引是常见的半结构化查询组合。

## 5. SQLite：一个文件就是一个数据库

### 5.1 核心机制

- **进程内嵌**：没有独立服务进程，没有网络协议，库就是磁盘上的一个文件（外加 WAL/SHM 文件）。
- **并发模型**：同一时刻只允许一个写者；默认 journal 模式下读写互斥。开启 `PRAGMA journal_mode=WAL` 后，读可以与写并发，但写仍然串行。
- **事务**：单库 ACID；`BEGIN` / `COMMIT` / `ROLLBACK` 可用；WAL 下读者看到一致快照。
- **类型系统**：动态类型 + 类型亲和性（type affinity），新版本支持 `STRICT` 表做严格约束。
- **能力边界**：支持部分索引、表达式索引、`RETURNING`、UPSERT、JSON1、FTS5 全文检索；不支持存储过程、复杂权限体系、真正的多写者集群。

### 5.2 优势

- 零安装、零运维、零网络开销，备份就是复制文件（或用 backup API）。
- 读取极快，适合读多写少、单机、嵌入式和边缘场景。
- Python 标准库自带 `sqlite3`，原型开发和测试成本极低。
- 生态在扩展：libSQL/Turso 提供复制与远程访问，Litestream 做持续备份。

### 5.3 典型坑

- **不要放在网络文件系统（NFS/SMB）上**：文件锁语义不可靠，容易损坏。
- **不要用多进程/多线程硬扛高并发写**：写锁会排队，需设置 `busy_timeout`，并把写操作串行化。
- **FastAPI 等线程模型**：`sqlite3` 连接默认不能跨线程复用，需 `check_same_thread=False` 并自行保证串行，或每线程一个连接。
- **没有用户与权限体系**：文件权限就是全部安全边界。
- **迁移能力弱**：复杂 `ALTER TABLE` 能力有限，生产 schema 演进要提前设计。

### 5.4 Python 最小示例

```python
import sqlite3

conn = sqlite3.connect("demo.db")
try:
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS demo_user ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "name TEXT NOT NULL, "
        "profile TEXT)"
    )
    conn.execute(
        "INSERT INTO demo_user (name, profile) VALUES (?, ?)",
        ("alice", '{"city": "Beijing"}'),
    )
    conn.commit()

    rows = conn.execute(
        "SELECT id, name, json_extract(profile, '$.city') FROM demo_user"
    ).fetchall()
    print(rows)
finally:
    conn.close()
```

要点：`sqlite3` 使用 `?` 占位符；`with conn` 只负责成功时提交、异常时回滚，**不会关闭连接**，长期运行的服务应显式 `close()` 或复用连接。

## 6. Redis：内存数据结构服务器

### 6.1 核心机制

- **数据结构**：string、list、hash、set、zset、stream、bitmap、HyperLogLog、GEO；Redis Stack 还提供 JSON、搜索和向量能力。
- **执行模型**：命令在单线程事件循环中串行执行（网络 I/O 可多线程），所以单条命令是原子的，但**没有回滚事务**。`MULTI/EXEC` 只是把命令打包顺序执行，中途出错不会撤销已执行命令；需要原子逻辑时用 Lua 脚本或 `WATCH` 做乐观锁。
- **持久化**：RDB 快照 + AOF 日志，可混合使用。AOF `everysec` 在宕机时仍可能丢约 1 秒数据，因此 Redis 通常不作为唯一事实来源。
- **高可用**：主从复制（异步）、Sentinel 故障转移、Cluster 分片（16384 个 hash slot）。
- **淘汰策略**：`maxmemory` + LRU/LFU/random/TTL 等策略；缓存场景必须显式配置，避免把内存打满。

### 6.2 优势

- 延迟极低，适合缓存、会话、验证码、限流、计数器、排行榜、去重。
- 数据结构语义直接贴合业务，例如 zset 做排行榜、HyperLogLog 做 UV 估算、stream 做轻量消息队列。
- 部署和运维简单，云托管成熟。
- 原子命令 + Lua 能覆盖大多数「读改写」并发场景。

### 6.3 典型坑

- **把 Redis 当主库**：持久化不是事务日志，宕机可能丢数据；除非业务能接受。
- **大 key / 热 key**：单个 hash/list 过大或某个 key 被高频访问，会拖慢整个实例。
- **`KEYS *` 和 `FLUSHALL`**：生产禁用；遍历用 `SCAN`。
- **缓存穿透/雪崩/击穿**：需要空值缓存、互斥重建、随机过期等配套策略。
- **分布式锁要谨慎**：单实例 `SET NX PX` 可用，但锁续期、误删、脑裂要用 Redlock 或接受其局限，并评估业务是否真的需要强一致锁。

### 6.4 Python 最小示例

```bash
uv add redis
```

```python
import redis

r = redis.Redis(
    host="127.0.0.1",
    port=6379,
    password="root123456",
    decode_responses=True,
)

r.set("user:1:name", "alice", ex=60)
r.hset("user:1", mapping={"name": "alice", "age": 18})
r.zadd("rank:daily", {"alice": 100, "bob": 88})
r.expire("user:1", 3600)

print(r.get("user:1:name"))
print(r.zrevrange("rank:daily", 0, 9, withscores=True))
```

要点：`decode_responses=True` 返回 `str` 而不是 `bytes`；异步场景使用 `redis.asyncio`，连接池由客户端内部管理。

## 7. MongoDB：文档型数据库

### 7.1 核心机制

- **数据模型**：collection 下存 BSON 文档，字段可嵌套数组和子文档；schema 灵活，但可以用 JSON Schema validator 做约束。
- **原子性**：单文档读写原子；多文档事务从 4.0 起支持，但要求副本集或分片集群，单机 standalone 不支持。
- **复制与分片**：副本集（1 primary + N secondary）提供故障转移；分片集群通过 mongos 路由，按 shard key 分布数据。
- **查询能力**：聚合管道（`$match`/`$group`/`$lookup`/`$facet`）、文本索引、地理索引、通配索引、TTL 索引。
- **一致性**：读关注（local/majority/snapshot）与写关注（w:1/majority）可调，默认偏性能。

### 7.2 优势

- 文档与对象模型接近，减少 ORM 映射和联表。
- schema 演进灵活，适合内容、配置、日志、事件、商品属性等半结构化数据。
- 原生分片和副本集，水平扩展路径清晰。
- 聚合管道能覆盖不少中等复杂度的分析需求。

### 7.3 典型坑

- **`$lookup` 不是免费 JOIN**：大集合关联性能差，建模时应尽量把常用数据放在同一文档。
- **无 schema 不等于不设计**：字段命名、类型、索引和文档边界仍要规划，否则后期数据质量失控。
- **深分页**：`skip` 很大时性能差，用 `_id`/游标范围分页。
- **索引选择**：复合索引字段顺序、多键索引基数、文本索引语言配置都会影响效果。
- **事务不是默认能力**：不要假设所有部署形态都支持多文档事务。

### 7.4 Python 最小示例

```bash
uv add pymongo
```

```python
from pymongo import MongoClient

client = MongoClient("mongodb://127.0.0.1:27017")
db = client["practice"]

db.users.insert_one({"name": "alice", "tags": ["vip"], "city": "Beijing"})
db.users.update_one({"name": "alice"}, {"$set": {"age": 18}})

for doc in db.users.find({"tags": "vip"}).limit(5):
    print(doc)

client.close()
```

要点：`find({"tags": "vip"})` 会匹配数组中包含该值的文档；异步场景常用 `motor`，ODM 可选 Beanie、MongoEngine、ODMantic。

## 8. 横向专题：把差异放到同一张桌子上

### 8.1 事务与隔离级别

| 隔离级别 | 脏读 | 不可重复读 | 幻读 | MySQL | PostgreSQL |
| --- | --- | --- | --- | --- | --- |
| READ UNCOMMITTED | 可能 | 可能 | 可能 | 支持 | 映射为 READ COMMITTED |
| READ COMMITTED | 否 | 可能 | 可能 | 支持 | 默认 |
| REPEATABLE READ | 否 | 否 | 快照读下基本避免 | 默认（next-key lock 辅助） | 快照隔离，幻读也避免，但可能写冲突 |
| SERIALIZABLE | 否 | 否 | 否 | 支持（锁更重） | SSI，冲突时抛出序列化失败，应用重试 |

- **SQLite**：单写者模型，事务接近串行化；WAL 下读快照一致，写事务排队。
- **Redis**：没有隔离级别和回滚；`MULTI/EXEC` 是命令批处理，`WATCH` 是乐观锁。
- **MongoDB**：单文档原子；事务内是快照隔离，跨文档事务需要副本集/分片，且应控制事务时长。

事务选型建议：

- 需要多表强一致、复杂回滚 → MySQL / PostgreSQL。
- 只需要单机本地一致 → SQLite。
- 只需要「一段命令别被打断」→ Redis Lua，而不是事务。
- 文档内嵌数据天然聚合 → MongoDB 单文档原子性通常够用。

### 8.2 并发与锁

| 数据库 | 并发模型 | 主要锁 | 注意事项 |
| --- | --- | --- | --- |
| MySQL | 多连接、多线程 | 行锁、间隙锁、表锁、MDL | 长事务、死锁检测、主从延迟 |
| PostgreSQL | 多进程 | 行锁、表锁、advisory lock | 连接成本高、长事务阻止 vacuum |
| SQLite | 进程内 | 文件锁 / 写锁 | 单写者，写操作要串行 |
| Redis | 单线程执行命令 | 无传统锁 | 大 key 阻塞全局，Lua 要短 |
| MongoDB | 多线程 | 文档级写锁（WiredTiger） | 热点文档更新会串行 |

### 8.3 索引与查询能力

| 能力 | MySQL | PostgreSQL | SQLite | Redis | MongoDB |
| --- | --- | --- | --- | --- | --- |
| 二级索引 | 有 | 有，类型最丰富 | 有 | 无（模块补充） | 有 |
| 部分索引 | 不支持 | 支持 | 支持 | — | 支持 |
| 表达式索引 | 8.0.13+ | 支持 | 支持 | — | 部分场景用计算字段 |
| 全文检索 | FULLTEXT（中文需 ngram） | tsvector + pg_trgm | FTS5 | RediSearch | text index |
| JSON 查询 | JSON 函数 + 生成列索引 | JSONB + GIN | JSON1 函数 | RedisJSON | 原生文档查询 |
| 地理能力 | 有空间索引 | PostGIS 最强 | 无原生 | GEO 命令 | 地理索引 |

### 8.4 扩展性与高可用

| 数据库 | 读扩展 | 写扩展 | 故障转移 | 典型方案 |
| --- | --- | --- | --- | --- |
| MySQL | 主从/只读副本 | 分库分表 | MHA/Group Replication/云托管 | Vitess、ShardingSphere |
| PostgreSQL | 流复制/逻辑复制 | 分区 + Citus 分片 | Patroni 等 | Citus、PgBouncer |
| SQLite | 文件复制/备份 | 不支持多写者 | 依赖上层 | Litestream、libSQL/Turso |
| Redis | 主从 | Cluster 分片 | Sentinel/Cluster | Redis Cluster |
| MongoDB | 副本集 | 原生分片 | 副本集选举 | mongos + config server |

### 8.5 许可协议（选型常被忽略）

- **MySQL**：GPLv2（含 FOSS 例外），闭源分发或特定商业场景需要商业授权。
- **PostgreSQL**：PostgreSQL License，类 BSD，宽松。
- **SQLite**：Public Domain。
- **Redis**：7.2 及以前 BSD-3；7.4 起改为 RSALv2/SSPLv1；社区分叉 Valkey 保持 BSD-3。
- **MongoDB**：SSPL（2018 年起），云厂商托管需注意合规。
- **Elasticsearch**：SSPL / Elastic License 2.0 双许可。
- **ClickHouse、DuckDB、Milvus、Qdrant、Chroma**：Apache-2.0 或 MIT 系，较宽松。

> 如果你的产品要闭源分发或做托管服务，许可协议和「是否触发 SSPL」必须提前确认，不要等上线后补课。

## 9. 同一个需求，五种库怎么写

以「用户表 + 标签 + 分页」为例，感受建模差异：

| 需求 | SQL 系（MySQL / PostgreSQL / SQLite） | Redis | MongoDB |
| --- | --- | --- | --- |
| 建结构 | `CREATE TABLE` / `CREATE INDEX` | 无 schema，直接写 key | 无 schema，直接插入文档 |
| 自增 ID | MySQL `AUTO_INCREMENT`；PG `IDENTITY`；SQLite `AUTOINCREMENT` | `INCR user:id` | 默认 `_id` ObjectId |
| 插入 | `INSERT INTO ... VALUES (...)` | `SET user:1 '{...}'` 或 `HSET` | `insert_one({...})` |
| 条件查询 | `WHERE name = ?` | 只能按 key/结构取，复杂条件靠 RediSearch | `find({"name": "alice"})` |
| Upsert | MySQL `ON DUPLICATE KEY UPDATE`；PG/SQLite `ON CONFLICT ... DO UPDATE` | `SET` 覆盖 / `HSET` | `update_one(..., upsert=True)` |
| 分页 | `LIMIT/OFFSET`，深翻用游标 | `ZRANGE` / `SCAN` | `skip/limit`，深翻用 `_id` 范围 |
| JSON 字段 | MySQL `JSON_EXTRACT`；PG `->`/`@>`；SQLite `json_extract` | RedisJSON / 序列化字符串 | 原生文档字段 |
| 事务 | `BEGIN ... COMMIT/ROLLBACK` | `MULTI/EXEC`（无回滚） | `session.start_transaction()` |

几个容易踩的细节：

- MySQL 的 `AUTO_INCREMENT`、PostgreSQL 的 `IDENTITY`、SQLite 的 `AUTOINCREMENT` 语义并不完全等价，SQLite 不加 `AUTOINCREMENT` 时会复用已删除的最大 rowid。
- MySQL 的参数占位符是 `%s`（PyMySQL），PostgreSQL 的 psycopg 也是 `%s`，SQLite 是 `?`，不要复制粘贴串库。
- MongoDB 的 `_id` 默认是 ObjectId，不是自增整数；需要业务序号时要单独设计。

## 10. 其他常用数据库速览

### 10.1 分析型 / OLAP

| 数据库 | 定位 | 适合 | 不适合 |
| --- | --- | --- | --- |
| ClickHouse | 列式 MPP，极致聚合性能 | 日志、埋点、报表、大宽表扫描 | 高频点更新、复杂多语句事务 |
| DuckDB | 进程内列式分析库 | 本地分析 Parquet/CSV、数据科学、单机 ETL | 多写者在线服务 |
| Apache Doris / StarRocks | 实时 OLAP | 实时数仓、联邦查询 | 小规模简单业务 |

ClickHouse 的关键点：MergeTree 系列表引擎、批量写入友好、`ALTER`/mutation 偏重、JOIN 能力在持续增强但不要按 OLTP 思路使用。DuckDB 则像「分析版 SQLite」，可以直接 `SELECT * FROM 'data.parquet'`。

### 10.2 搜索型

| 数据库 | 定位 | 说明 |
| --- | --- | --- |
| Elasticsearch | 分布式倒排索引 | 近实时（默认约 1s refresh），全文检索、聚合、日志分析；不是主库 |
| OpenSearch | Elasticsearch 的开源分叉 | API 类似，许可更宽松 |

搜索型数据库的正确姿势：业务主库保存事实，搜索库保存「为检索优化的副本」，通过 CDC/消息同步，并接受最终一致。

### 10.3 时序型

| 数据库 | 定位 | 说明 |
| --- | --- | --- |
| InfluxDB | 专用时序库 | 指标、监控、IoT；3.x 基于列式引擎重写 |
| TimescaleDB | PostgreSQL 扩展 | 继续用 SQL 和 PG 生态，按时间分区 |
| Prometheus | 指标采集 + 本地 TSDB | 监控事实标准，不适合当业务库 |

时序场景优先看「写入吞吐、保留策略、降采样、标签基数」，而不是事务能力。

### 10.4 图数据库

| 数据库 | 定位 | 说明 |
| --- | --- | --- |
| Neo4j | 原生图数据库 | Cypher 查询、路径遍历、推荐/风控/知识图谱；社区版 GPLv3，企业版商用 |

关系深度超过 3~4 层、查询模式以「路径」为主时，图数据库比关系型递归 JOIN 更自然；但如果只是简单父子关系，别急着上图库。

### 10.5 宽列 / 大规模写入

| 数据库 | 定位 | 说明 |
| --- | --- | --- |
| Apache Cassandra | 去中心化宽列 | 最终一致、无 JOIN、写入扩展性强；适合海量时序/消息类数据 |
| HBase | HDFS 上的宽列 | 大数据生态、稀疏大表；运维重 |

### 10.6 商业关系型

| 数据库 | 定位 | 说明 |
| --- | --- | --- |
| Oracle | 企业级商业库 | PL/SQL、RAC、成熟的企业功能与支持；成本高 |
| SQL Server | 微软生态商业库 | T-SQL、与 .NET/Azure 集成好；Express 版可免费起步 |

已有企业系统、强合规/支持需求时再考虑；新项目若没有历史包袱，通常优先开源方案。

## 11. AI Agent 场景：向量库与记忆存储

Agent 开发常见的是「组合拳」，而不是单一数据库：

| 需求 | 常用方案 | 说明 |
| --- | --- | --- |
| 短期会话缓存 | Redis | TTL + hash/list 存最近消息、限流、工具调用状态 |
| 长期记忆 / 知识库 | PostgreSQL + pgvector | 元数据、权限、版本、向量检索放一套库，事务一致 |
| 高召回向量检索 | Milvus / Qdrant | 专用向量库，支持 HNSW/IVF、过滤、分片 |
| 本地单用户 Agent | SQLite / DuckDB | checkpoint、会话历史、本地知识索引，零运维 |
| 原型 / 小规模 RAG | Chroma | 嵌入式优先，API 简单，适合快速验证 |
| 托管向量检索 | Pinecone / MongoDB Atlas Vector Search / ES dense_vector | 省运维，按量付费，注意厂商锁定 |

选型要点：

- **向量维度和规模**：几万条以内 pgvector 足够；百万级以上再考虑专用向量库。
- **过滤条件**：业务常带租户、权限、时间过滤，优先选支持「向量 + 标量过滤」且过滤不拖垮召回的系统。
- **混合检索**：关键词 + 向量 + 重排（rerank）通常比纯向量更稳，Elasticsearch/OpenSearch 也能承担。
- **一致性**：记忆写入和业务数据是否要同事务？要的话 pgvector 的优势明显。

## 12. 场景选型矩阵

| 场景 | 首选 | 备选 | 关键判断 |
| --- | --- | --- | --- |
| 电商/交易业务主库 | MySQL | PostgreSQL | 团队熟悉度、分库分表生态、事务与一致性 |
| 复杂报表 + 业务库混合 | PostgreSQL | MySQL + ClickHouse | 是否需要 JSONB/GIS/窗口/CTE/扩展 |
| 高并发缓存、会话、验证码 | Redis | Memcached | 数据结构、持久化要求、集群模式 |
| 排行榜 / 计数器 / 限流 | Redis | — | zset、原子 `INCR`、过期策略 |
| 轻量消息队列 | Redis Stream | Kafka/RabbitMQ | 是否需要重放、堆积、消费组语义 |
| 全文检索 | Elasticsearch | PG + pg_trgm / MySQL FULLTEXT | 数据量、中文分词、近实时要求 |
| 日志 / 埋点 / 实时报表 | ClickHouse | Doris/StarRocks | 写入批量、聚合维度、留存周期 |
| 监控指标 / IoT | InfluxDB / TimescaleDB | Prometheus | 标签基数、降采样、SQL 偏好 |
| 社交/推荐/知识图谱 | Neo4j | PostgreSQL 递归查询 | 路径深度、图算法需求 |
| 桌面/CLI/移动端/边缘 | SQLite | DuckDB（分析） | 单机、零运维、读多写少 |
| 本地数据分析 | DuckDB | SQLite | Parquet/CSV、列式扫描 |
| 内容/商品属性/配置 | MongoDB | PostgreSQL JSONB | schema 变化频率、文档边界、事务需求 |
| RAG / Agent 记忆 | PostgreSQL + pgvector | Qdrant/Milvus/Chroma | 规模、过滤、是否需要与业务同库 |
| 企业存量系统集成 | Oracle/SQL Server | — | 历史包袱、合规与支持合同 |
| 海量写入、宽表 | Cassandra/HBase | ClickHouse | 一致性要求、查询模式、运维能力 |

## 13. 选型决策树

```text
数据是否必须强事务、强一致？
├─ 是 → 数据规模和部署形态？
│   ├─ 单机 / 嵌入式 / 移动端 / 本地工具 → SQLite
│   ├─ 业务主库，团队熟悉 MySQL，生态优先 → MySQL
│   └─ 复杂查询、JSONB、GIS、扩展、向量 → PostgreSQL
├─ 否 → 数据形态是什么？
│   ├─ 半结构化文档、schema 常变 → MongoDB
│   ├─ 缓存 / 会话 / 计数 / 排行榜 → Redis
│   ├─ 全文检索 → Elasticsearch
│   ├─ 海量日志 / 聚合分析 → ClickHouse
│   ├─ 时间序列指标 → InfluxDB / TimescaleDB
│   ├─ 多层关系 / 路径查询 → Neo4j
│   └─ 本地文件分析 → DuckDB
└─ 是否接受最终一致？
    ├─ 是 → 搜索库、缓存、读副本都可以异步同步
    └─ 否 → 回到关系型主库 + 事务，别用缓存充当事实来源
```

一个实用原则：**先用一个主库把业务跑通，再按瓶颈引入专用存储**。过早引入多套数据库，运维和一致性成本通常高于收益。

## 14. Python 生态速查

| 数据库 | 同步驱动 | 异步驱动 | ORM / ODM | 备注 |
| --- | --- | --- | --- | --- |
| MySQL | PyMySQL、mysqlclient | asyncmy、aiomysql | SQLAlchemy、Django ORM | 占位符 `%s`；连接池用 SQLAlchemy 或 DBUtils |
| PostgreSQL | psycopg 3、psycopg2 | psycopg 3 AsyncConnection、asyncpg | SQLAlchemy、Django ORM | 新项目优先 psycopg 3 |
| SQLite | `sqlite3`（标准库）、APSW | aiosqlite | SQLAlchemy | 占位符 `?`；注意线程与写串行 |
| Redis | redis-py | redis.asyncio | 无（缓存层自封装） | `decode_responses=True` 常用 |
| MongoDB | pymongo | motor | Beanie、MongoEngine、ODMantic | BSON 文档，注意时区与 Decimal |
| ClickHouse | clickhouse-connect | clickhouse-connect（含异步） | — | 批量写入优于单条 |

连接池建议：

- 关系型数据库：应用侧用 SQLAlchemy pool 或 psycopg_pool；PostgreSQL 高并发再加 PgBouncer。
- Redis：客户端自带连接池，不要每次请求新建客户端。
- MongoDB：`MongoClient` 本身线程安全且自带连接池，进程内复用一个实例。

## 15. 常见误区 FAQ

**Q1：Redis 能当主数据库吗？**
不建议。它的持久化不是事务日志，宕机可能丢数据；除非业务明确接受，或使用具备更强持久化保证的商业版本，并做好降级方案。

**Q2：MongoDB 是不是不用设计 schema？**
不是。灵活 schema 只意味着「改起来方便」，不意味着「不用想」。字段命名、类型、索引、文档边界、数据校验都要设计。

**Q3：SQLite 能上生产吗？**
能，但要限定场景：单机服务、桌面/移动端、边缘设备、读多写少。多写者 Web 后端、网络文件系统、高并发写入不适合。

**Q4：MySQL 和 PostgreSQL 怎么选？**
看团队和业务：需要成熟分库分表生态、云托管选择多、团队熟悉 → MySQL；需要 JSONB、GIS、复杂 SQL、扩展和向量 → PostgreSQL。两者都能承担绝大多数业务。

**Q5：一个项目可以同时用多种数据库吗？**
可以，这叫 polyglot persistence。但每多一套存储就多一份备份、监控、权限、故障演练成本；先证明瓶颈，再引入。

**Q6：隔离级别越高越好吗？**
不是。SERIALIZABLE 会显著增加锁冲突和重试成本；大多数业务在 READ COMMITTED / REPEATABLE READ 下配合唯一约束和乐观锁就够了。

**Q7：Redis 持久化开启就等于数据安全了吗？**
不等于。RDB 有快照间隔，AOF `everysec` 仍可能丢约 1 秒；关键数据必须落在事务型数据库。

**Q8：MongoDB 的 `$lookup` 能替代 JOIN 吗？**
能表达类似语义，但性能和优化空间通常不如关系型 JOIN。高频关联数据应优先考虑文档内嵌或冗余。

**Q9：向量库一定要单独部署吗？**
不一定。数据量不大、又要和业务数据同事务时，pgvector 往往更省事；百万级以上或高并发检索再考虑 Milvus/Qdrant。

**Q10：SQLite 和 DuckDB 怎么选？**
在线事务、点查、应用内嵌 → SQLite；批量扫描 Parquet/CSV、聚合分析 → DuckDB。两者都轻量，但优化方向不同。

## 16. 学习与练习路径

结合本仓库的 Python 学习进度，建议按下面顺序上手：

1. **SQLite**：标准库 `sqlite3`，零环境成本，先把 SQL、事务、索引练熟。
2. **MySQL**：用 Docker 起一个实例，练 PyMySQL、连接池、事务回滚、主从概念。
3. **Redis**：练五种基础数据结构、过期、排行榜、缓存穿透/雪崩策略。
4. **PostgreSQL**：练 JSONB、GIN 索引、窗口函数、`EXPLAIN`、pgvector。
5. **MongoDB**：练文档建模、聚合管道、索引、副本集概念。
6. **扩展选型**：按业务需要再学 ClickHouse、Elasticsearch、Neo4j 或向量库。

环境搭建和依赖管理可参考 [uv 使用指南](./uv-guide.md)；本仓库的 MySQL、Redis 练习环境已经用 Docker 容器落地，可直接复用。

---

**一句话收尾**：数据库选型不是「谁更强」，而是「谁的错误模型和你的业务最匹配」。先明确一致性、并发、查询模式和运维能力，再谈语法偏好。
