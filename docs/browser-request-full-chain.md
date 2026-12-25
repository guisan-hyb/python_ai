# 浏览器访问互联网资源全链路详解（从按下回车到看到页面）

> 适用范围：所有 Web 访问场景（网页、H5、后台系统、小程序背后的 HTTPS 请求）。
> 定位：从 0 基础也能顺着读的“超详细全景图”。前半段讲网络链路，中间重点讲认证与鉴权，后半段讲服务端处理、响应返回与浏览器渲染。
> 实测：2026-12-22 于本机 macOS 执行，公网样本 `https://github.com/`，本地对照 `02_advanced/11_fastapi_bookmgr`（FastAPI + Vue）。

---

## 30 秒速览

一次浏览器访问，完整走完是这 12 步：

1. 浏览器解析 URL，补全协议，检查 HSTS / 缓存 / Service Worker
2. **DNS** 把域名解析成 IP
3. **TCP** 三次握手建立连接（HTTP/3 则走 QUIC）
4. **TLS** 握手：验证服务器证书、协商会话密钥
5. 浏览器发出 **HTTP 请求**
6. 请求经过网络与中间设施：CDN → DDoS/WAF → 负载均衡 → API 网关 / 反向代理
7. 服务端做**认证**（你是谁）：Session、JWT、OAuth2/OIDC、SSO、API Key、mTLS、MFA……
8. 服务端做**授权**（你能干什么）与业务处理：缓存、数据库、消息队列、外部服务、事务
9. 生成 **HTTP 响应**：状态码、响应头、JSON/HTML、压缩
10. 响应原路返回，中间可能被压缩、缓存、改写
11. 浏览器处理响应：重定向、缓存、状态码判断
12. 渲染流水线：HTML → DOM、CSS → CSSOM、JS 执行、Layout/Paint/Composite；SPA 再发 API 请求二次渲染

一句话：**“查地址（DNS）→ 修路（TCP/TLS）→ 寄信（HTTP）→ 过安检（中间设施）→ 验身份（认证）→ 办事（业务）→ 回信（响应）→ 拆信展示（渲染）”。**

---

## 目录

- [1. 全景地图](#1-全景地图)
- [2. 第 0 步：浏览器解析 URL 与本地准备](#2-第-0-步浏览器解析-url-与本地准备)
- [3. 第 1 步：DNS 解析——域名变 IP](#3-第-1-步dns-解析域名变-ip)
- [4. 第 2 步：建立连接——TCP 三次握手与 QUIC](#4-第-2-步建立连接tcp-三次握手与-quic)
- [5. 第 3 步：TLS 握手——加密通道与证书校验](#5-第-3-步tls-握手加密通道与证书校验)
- [6. 第 4 步：HTTP 请求与网络中间设施](#6-第-4-步http-请求与网络中间设施)
- [7. 第 5 步：认证与鉴权全解析（重点）](#7-第-5-步认证与鉴权全解析重点)
- [8. 第 6 步：服务端内部处理](#8-第-6-步服务端内部处理)
- [9. 第 7 步：生成响应与原路返回](#9-第-7-步生成响应与原路返回)
- [10. 第 8 步：浏览器渲染管线](#10-第-8-步浏览器渲染管线)
- [11. 第 9 步：异常与分支全链路](#11-第-9-步异常与分支全链路)
- [12. 本次实测数据](#12-本次实测数据)
- [13. 排查手册：按层定位问题](#13-排查手册按层定位问题)
- [14. 安全清单](#14-安全清单)
- [15. 一页速记（面试版）](#15-一页速记面试版)
- [16. 附：对照本项目（110_fastapi_bookmgr）](#16-附对照本项目110_fastapi_bookmgr)

---

## 1. 全景地图

### 1.1 端到端时序图

```text
用户                浏览器                网络设备/中间层                 服务端                         存储/依赖
 │                     │                        │                          │                              │
 │ 输入 URL + 回车     │                        │                          │                              │
 │────────────────────>│                        │                          │                              │
 │                     │ 解析 URL / 查缓存 / HSTS│                          │                              │
 │                     │ DNS 查询 ─────────────>│ DNS 服务器               │                              │
 │                     │<──────── IP 地址 ──────│                          │                              │
 │                     │ TCP 握手（SYN/SYN-ACK/ACK）──────────────────────> │                              │
 │                     │ TLS 握手（ClientHello…Certificate…Finished）──────> │                              │
 │                     │ HTTP 请求 ────────────>│ CDN/WAF/LB/网关/反代 ───>│ 认证 → 授权 → 路由 → 业务    │
 │                     │                        │                          │ 缓存/DB/MQ/外部服务 ────────>│
 │                     │                        │                          │<──────── 数据/结果 ──────────│
 │                     │<──────── HTTP 响应 ────│<──────── HTTP 响应 ──────│ 组装响应（状态码/头/体）      │
 │                     │ 解析/缓存/执行 JS      │                          │                              │
 │<──── 看到的页面 ────│                        │                          │                              │
 │                     │ 若为 SPA：再发 /api 请求（带 Cookie 或 Bearer Token）│                              │
```

### 1.2 分层视角

| 层 | 关注点 | 常见协议/技术 |
|---|---|---|
| 应用层（浏览器） | 输入 URL、缓存、渲染、JS | HTML/CSS/JS、DOM、Service Worker |
| 名称解析 | 域名 → IP | DNS、DoH/DoT、DNSSEC |
| 传输层 | 可靠传输、拥塞控制 | TCP、UDP、QUIC |
| 安全层 | 加密、完整性、服务器身份 | TLS 1.2/1.3、证书、SNI、ALPN |
| 应用协议 | 请求/响应语义 | HTTP/1.1、HTTP/2、HTTP/3 |
| 接入与加速 | 就近访问、缓存、防护 | CDN、Anycast、WAF、DDoS 防护 |
| 流量调度 | 分发、转发、网关能力 | 四层/七层负载均衡、API 网关、反向代理 |
| 身份与权限 | 认证、授权、审计 | Session、JWT、OAuth2/OIDC、SSO、MFA、RBAC |
| 业务与数据 | 业务逻辑、持久化 | 应用服务、Redis、MySQL、消息队列、微服务 |

---

## 2. 第 0 步：浏览器解析 URL 与本地准备

### 2.1 URL 结构

```text
https://user:pass@www.example.com:8443/path/to/page?sort=hot&page=2#comments
└─┬─┘   └────┬────┘ └──────┬───────┘└┬─┘└──────┬──────┘└──────┬──────┘└──┬───┘
协议      用户信息        主机(域名)   端口      路径            查询参数     片段
```

- **协议**：`http` / `https`；浏览器会补全（输入 `example.com` 默认走 HTTPS，部分浏览器先尝试 HTTPS）。
- **主机**：域名或 IP；决定 DNS 查询目标，也影响 Cookie 作用域与同源判断。
- **端口**：HTTPS 默认 443，HTTP 默认 80。
- **路径 + 查询**：发给服务端；**片段 `#comments` 不会发给服务端**，只在浏览器内部使用（锚点/前端路由）。
- **用户信息 `user:pass@`**：现代浏览器基本禁用或警告，不要用。

### 2.2 同源（Origin）的定义

```text
Origin = 协议 + 主机 + 端口

https://a.com       vs https://a.com:443     → 同源（默认端口等价）
http://a.com        vs https://a.com         → 跨源（协议不同）
https://a.com       vs https://b.a.com       → 跨源（主机不同）
https://a.com:443   vs https://a.com:8443    → 跨源（端口不同）
http://localhost:5173 vs http://127.0.0.1:5173 → 跨源（主机名不同）
```

同源策略是浏览器安全边界：JS 默认只能读取同源响应。跨源读取需要服务端 CORS 允许。

> 注意：同源策略是**浏览器保护用户**的规则（防止别的网站偷读当前站点的响应/凭证），不是服务端防火墙；curl、脚本、爬虫不受它约束。CORS 只是让浏览器允许跨源读取，不是鉴权，也不防止服务端被攻击。

### 2.3 浏览器本地先做的几件事

1. **判断输入**：是搜索词还是 URL。
2. **HSTS**：如果域名在 HSTS 列表里，浏览器强制把 `http://` 升级为 `https://`，不发明文请求。
3. **查缓存**：浏览器 HTTP 缓存、Service Worker 可能直接返回响应，连网络都不走（强缓存命中）。
4. **安全检测**：部分浏览器查 Safe Browsing 黑名单。
5. **多进程分工**（以 Chrome 为例）：浏览器进程负责导航；网络服务做 DNS/TCP/TLS/HTTP；渲染进程负责 HTML/CSS/JS 与绘制。

### 2.4 浏览器缓存速记

| 机制 | 由什么控制 | 行为 |
|---|---|---|
| 强缓存 | `Cache-Control: max-age=...`、`Expires` | 未过期直接用本地缓存，不发请求 |
| 协商缓存 | `ETag`/`If-None-Match`、`Last-Modified`/`If-Modified-Since` | 发请求问服务端，未变则回 `304`，省流量 |
| 不缓存 | `Cache-Control: no-store` | 敏感接口（登录、支付）常用 |

---

## 3. 第 1 步：DNS 解析——域名变 IP

### 3.1 完整解析链路

```text
浏览器 DNS 缓存
  → 操作系统 hosts（/etc/hosts）
  → 系统 DNS 缓存
  → 递归解析器（ISP DNS / 公司 DNS / 1.1.1.1 / 8.8.8.8）
      → 根域名服务器（.）
      → 顶级域服务器（.com / .cn）
      → 权威 DNS 服务器（域名管理方，如阿里云 DNS、Cloudflare）
  → 返回 A/AAAA/CNAME 记录 + TTL
  → 浏览器拿到 IP（可能多个，按策略/Happy Eyeballs 选择 IPv6 或 IPv4）
```

- **递归查询**：客户端只问递归解析器一次，由它去跑完后面的迭代查询。
- **缓存与 TTL**：记录带 TTL，过期才重新查；所以改 DNS 后不会立刻全网生效。
- **CNAME 与 CDN**：`www.example.com` 常 CNAME 到 CDN 厂商域名，最后解析到**离用户最近的边缘节点 IP**。
- **Anycast**：同一 IP 在多地同时宣告，由 BGP 路由把用户带到最近节点。
- **加密 DNS**：DoH（DNS over HTTPS）、DoT（DNS over TLS）防窃听；DNSSEC 防记录被篡改。

### 3.2 常见记录类型

| 类型 | 含义 |
|---|---|
| A | 域名 → IPv4 |
| AAAA | 域名 → IPv6 |
| CNAME | 域名 → 另一个域名（别名，CDN 常用） |
| MX | 邮件服务器 |
| TXT | 验证/SPF 等文本 |
| NS | 该域名的权威 DNS 服务器 |

### 3.3 排查命令与本次实测

```bash
dig +short github.com A
# 本次实测：20.247.166.64

dig +short www.baidu.com
# 本次实测：www.a.shifen.com. → 124.237.178.35 / 124.237.178.212

dig +trace example.com   # 观察从根到权威的完整迭代过程
cat /etc/hosts           # macOS 本机 hosts
scutil --dns             # macOS 查看系统 DNS 配置
```

有趣现象：本次 `dig` 得到 `github.com → 20.247.166.64`，而随后 `curl` 实际连的是 `20.205.243.166:443`。原因是域名有多条 A 记录 / Anycast / CDN 调度，不同查询时间与策略可能选到不同边缘 IP。

---

## 4. 第 2 步：建立连接——TCP 三次握手与 QUIC

### 4.1 TCP 三次握手

```text
客户端                                    服务器
  │── SYN(seq=x) ─────────────────────────>│   我想建连接，初始序号 x
  │<────────── SYN-ACK(seq=y, ack=x+1) ────│   收到；我的初始序号 y
  │── ACK(ack=y+1) ───────────────────────>│   确认
  │         连接建立，可以传数据             │
```

**为什么是三次**：双方都要确认“我发得出、收得到”，并且同步各自的初始序号。两次不够（服务器无法确认客户端收到了自己的 SYN-ACK）。

### 4.2 QUIC（HTTP/3 的传输层）

- 跑在 **UDP** 上，把 TLS 1.3 与传输握手整合，常见 **1-RTT** 建连，恢复会话可 **0-RTT**。
- 队头阻塞只在单个流内，解决了 TCP 层面的队头阻塞。
- 支持连接迁移（切换 Wi-Fi/5G 不断连）。

### 4.3 现实网络路径

```text
你的设备 → 家庭/公司路由器（NAT） → 运营商接入网 → 骨干网（BGP 选路）
 → 目标机房 / CDN 边缘节点（Anycast）
```

- 家用路由器做 NAT：把内网 `192.168.x.x:随机端口` 映射为公网 IP:端口。
- 防火墙可能直接 `DROP` 或 `REJECT`，表现为超时或 connection refused。

---

## 5. 第 3 步：TLS 握手——加密通道与证书校验

HTTPS = HTTP + TLS。TLS 解决三件事：

1. **加密**：内容不可被中间人偷看（机密性）
2. **完整性**：内容不可被篡改
3. **身份认证**：确认自己连的是“真的 github.com”，不是伪造站点

### 5.1 TLS 1.3 握手（简化）

```text
客户端                                                  服务器
  │── ClientHello ─────────────────────────────────────>│
  │   支持的 TLS 版本 / 加密套件 / SNI(域名) / ALPN /    │
  │   key_share（密钥协商参数）/ 随机数                  │
  │<── ServerHello + 加密扩展 + Certificate ────────────│
  │   + CertificateVerify + Finished                    │
  │   证书含：站点公钥、域名、签发 CA、有效期            │
  │   校验证书链：CA 是否受信任、域名是否匹配、是否过期  │
  │── Finished ────────────────────────────────────────>│
  │         会话密钥协商完成，开始加密传 HTTP            │
```

- **TLS 1.3 只需 1-RTT**；TLS 1.2 通常 2-RTT，且 RSA 密钥交换已废弃。
- **SNI（Server Name Indication）**：一个 IP 托管多个 HTTPS 站点时，ClientHello 里带域名，服务器据此选证书。
- **ALPN**：协商应用层协议，常见结果 `h2`（HTTP/2）或 `http/1.1`。
- **证书信任链**：站点证书 → 中间 CA → 根 CA（内置在系统/浏览器信任库）。
- **证书吊销**：OCSP / CRL 检查；证书过期或域名不匹配时浏览器会拦截并红字警告。
- **mTLS（双向 TLS）**：除了服务器出证书，客户端也出证书，常用于微服务、零信任内网（见 7.8）。

### 5.2 本次实测（github.com）

```text
Connected to github.com (20.205.243.166) port 443
SSL connection using TLSv1.3 / AEAD-CHACHA20-POLY1305-SHA256
ALPN: server accepted h2
subject: CN=github.com
issuer: C=GB; O=Sectigo Limited; CN=Sectigo Public Server Authentication CA DV E36
using HTTP/2
```

耗时分解（curl 实测）：

| 阶段 | 时间点 | 本阶段耗时（约） |
|---|---|---|
| DNS 解析 | `0.022s` | 22ms |
| TCP 连接建立 | `0.112s` | 90ms |
| TLS 握手完成 | `0.213s` | 101ms |
| 首字节到达（TTFB） | `0.304s` | 91ms |
| 整个请求完成 | `0.808s` | 504ms（内容传输） |

> 注意：TLS 加密通道只证明“服务器身份 + 通道安全”，**不代表用户已登录**。用户身份认证是应用层（或 mTLS 客户端证书）的事，见下一节。

---

## 6. 第 4 步：HTTP 请求与网络中间设施

### 6.1 HTTP 请求报文

```http
GET /api/books?page=1 HTTP/2
Host: app.example.com
User-Agent: Mozilla/5.0 ...
Accept: application/json
Accept-Encoding: gzip, br
Authorization: Bearer eyJhbGciOi...
Cookie: sid=abc123; theme=dark
Origin: https://app.example.com
Referer: https://app.example.com/books
X-Request-ID: 7f3c...
```

常见请求头速查：

| 头 | 作用 |
|---|---|
| `Host` / `:authority` | 目标站点（HTTP/2 用 `:authority`） |
| `User-Agent` | 客户端标识 |
| `Accept` / `Accept-Encoding` / `Accept-Language` | 期望的响应类型/压缩/语言 |
| `Cookie` | 浏览器自动携带的同域 Cookie（Session 认证核心） |
| `Authorization` | 显式凭证，如 `Bearer <JWT>`、`Basic ...` |
| `Origin` | 跨域请求的来源，用于 CORS 校验 |
| `Referer` | 来源页面（隐私策略可裁剪） |
| `Content-Type` | 请求体格式：`application/json`、`application/x-www-form-urlencoded`、`multipart/form-data` |
| `Content-Length` | 请求体字节数 |
| `If-None-Match` / `If-Modified-Since` | 协商缓存 |
| `X-Forwarded-For` / `X-Real-IP` | 反代追加的真实客户端 IP（**不可盲信**） |

### 6.2 一次请求经过的中间设施

下面按从外到内的常见顺序列举；实际部署会合并或省略（例如云负载均衡同时做 TLS、WAF、路由，API 网关同时承担反向代理职责）。

```text
浏览器
  → CDN 边缘节点（静态缓存、TLS 终止、就近接入）
  → DDoS 清洗 / WAF（IP 黑白名单、SQLi/XSS 规则、限流、人机验证）
  → 负载均衡（L4 四层 / L7 七层；健康检查；会话保持）
  → API 网关（统一鉴权、限流、路由、灰度、日志、指标）
  → 反向代理（Nginx/Envoy：静态资源、/api 转发、压缩、缓存）
  → 应用进程（Uvicorn/Gunicorn/Node/PHP-FPM...）
```

各组件一句话：

- **CDN**：把静态资源（JS/CSS/图片/字体）缓存到离用户近的节点，未命中再“回源”到源站；动态 API 一般不走缓存或只做短缓存。
- **DDoS 防护**：识别并丢弃流量型/应用层攻击流量，常见清洗中心 + Anycast。
- **WAF（Web 应用防火墙）**：按规则拦截 SQL 注入、XSS、命令执行、恶意爬虫，可返回 403 或验证码页。
- **负载均衡**：
  - 四层（L4）：按 IP+端口转发 TCP/UDP，性能高，不理解 HTTP；
  - 七层（L7）：按域名/路径/Header/Cookie 路由，可 TLS 终止、改写、灰度。
  - 健康检查：剔除故障实例；会话保持（sticky session）用于有状态服务。
- **API 网关**：所有 API 的统一入口，常负责认证、限流、配额、路由、协议转换、可观测性。
- **反向代理**：站在服务端前面转发请求（如 Nginx `proxy_pass`）；会追加 `X-Forwarded-For`、`X-Forwarded-Proto` 等头，应用要正确配置信任的代理层，防止客户端伪造。

正向代理、反向代理的区别，以及“统一入口”的原理见 6.5、6.6。

### 6.3 代理相关头的安全

```text
X-Forwarded-For: 客户端IP, 代理1IP, 代理2IP
X-Real-IP: 真实客户端IP
X-Forwarded-Proto: https
Forwarded: for=...;proto=https;host=...
```

**坑**：如果应用直接信任客户端传来的 `X-Forwarded-For` 做 IP 白名单或限流，攻击者可以伪造。正确做法是只在可信反代后面取最右侧/指定跳数的地址。

### 6.4 连接复用与协议版本

- HTTP/1.1：Keep-Alive 复用 TCP 连接，但队头阻塞明显。
- HTTP/2：单 TCP 连接上多路复用（同一连接并发多个流），头部压缩（HPACK）；但 TCP 层丢包仍会阻塞所有流。
- HTTP/3：基于 QUIC（UDP），流之间互不阻塞，支持 0-RTT/连接迁移。

### 6.5 正向代理 vs 反向代理

核心区别：**代表谁、配置在谁那里、隐藏谁。**

```text
正向代理：客户端主动配置代理，代理代表客户端去访问外网
  浏览器/App ──> 正向代理（公司出口代理 / VPN / Clash）──> 外部服务器
  外部服务器只看到代理 IP，不知道真实客户端；客户端知道目标服务器

反向代理：服务端部署代理，代理代表服务端接收请求
  客户端 ──> 反向代理（Nginx / 网关 / CDN 边缘）──> 一组后端服务器
  客户端只知道统一入口域名/VIP，不知道后端真实 IP/端口；后端只信任代理
```

| 维度 | 正向代理 | 反向代理 |
|---|---|---|
| 代表谁 | 代表客户端 | 代表服务端 |
| 配置在哪里 | 客户端（系统/浏览器/软件） | 服务端（Nginx/网关/负载均衡/CDN） |
| 隐藏谁 | 隐藏客户端 | 隐藏后端服务器 |
| 客户端知道最终服务器吗 | 知道目标地址 | 一般只知道入口域名/VIP |
| 典型用途 | 公司出口审计、VPN/科学上网、客户端缓存、抓包调试、绕过地域限制 | 统一入口、TLS 终止、路由、负载均衡、缓存、压缩、WAF、限流、隐藏内网拓扑 |
| 例子 | Clash、Squid、公司 HTTP 代理、浏览器代理设置 | Nginx `proxy_pass`、Envoy、API 网关、云负载均衡、CDN 边缘节点 |

判断口诀：**帮客户端出去的是正向代理，帮服务器挡在前面的是反向代理。**

几个容易混的身份：

- **CDN**：本质是分布式的“边缘反向代理 + 缓存”，位于源站之前；
- **API 网关**：带鉴权、限流、路由、可观测性的专门反向代理；
- **负载均衡**：一种分发能力，可以独立存在（四层 LB），也可以内置在反向代理/云网关里；
- 实际产品里这些角色经常合并成一个组件。

### 6.6 反向代理的核心价值：统一入口

反向代理最根本的作用，是给客户端一个**逻辑统一入口**：客户端只认稳定地址 `https://app.example.com`，不需要知道后面有多少台后端、各自 IP/端口是什么。

```text
客户端
  │  只认识 https://app.example.com
  ▼
CDN / WAF（可选）
  ▼
四层负载均衡（可选）
  ▼
反向代理 / API 网关集群（Nginx / Envoy）
  ├─ /      → 前端静态资源
  ├─ /api   → 后端实例池 10.0.1.11:8000、10.0.1.12:8000 …
  └─ /ws    → WebSocket 实例池
  ▼
后端服务（多实例、多端口、多语言，可随时扩缩容/滚动发布）
  ▼
MySQL / Redis（只在私网，仅允许应用访问）
```

**统一入口带来的三层价值**

| 层次 | 作用 | 例子 |
|---|---|---|
| 对外解耦 | 客户端只认稳定入口，不关心后端拓扑变化 | 后端从 2 台扩到 10 台、滚动发布换 IP，对客户端透明 |
| 集中治理 | 安全、协议与流量策略只配一处 | TLS 证书、HTTP/2/3、压缩、缓存、CORS、WAF、限流、日志、灰度 |
| 对内解耦 | 后端可多实例、多语言、多端口，统一健康检查 | `/api` 转新服务、`/legacy` 转旧系统、故障实例自动剔除 |

**为什么要反代，而不是直接暴露后端 IP**

| 直接暴露后端 | 经过反向代理 |
|---|---|
| 多实例/扩容时客户端要面对多个 IP，DNS/切换复杂 | 客户端只认域名，扩缩容和后端 IP 变化无感 |
| 每个后端实例都要自己配 HTTPS 证书、续期 | 证书集中在入口管理，后端走内网 HTTP/mTLS |
| 每个实例直接面对公网扫描、DDoS、暴力破解 | 入口统一做 WAF、DDoS 清洗、限流、IP 黑白名单 |
| 攻击者可绕过 WAF/限流直接打源站 | 安全组/防火墙只放行代理或 CDN 回源 IP |
| 内部端口、拓扑、服务数量暴露 | 客户端只能看到入口，看不到内网 IP 和端口 |
| 前端和 API 不同源，要 CORS/预检 | 入口按路径分流（`/` 静态、`/api` 后端），可保持同源 |

**几个关键澄清**

1. **“统一入口”是逻辑唯一，不是物理单点**
   反向代理本身要做高可用：多副本 + VIP/Keepalived、云负载均衡、K8s Service、DNS 多 IP/Anycast 等；否则入口会成为新的单点故障（SPOF）。
2. **反向代理 ≠ 负载均衡**
   反向代理是“代表服务端接收并转发”的角色；负载均衡是“把流量分给多个健康实例”的能力。二者常集成（如 Nginx `upstream`），也可分层（四层 LB 在反向代理之前）。四层按 IP+端口转发，七层按域名/路径/Header/Cookie 路由。
3. **CDN 通常在反向代理的前面**
   CDN 是分布式的边缘反向代理 + 缓存：缓存命中直接在边缘返回，未命中再回源到源站反向代理/应用。
4. **同源不是“有反代就自动获得”**
   还要把前端页面和 `/api` 挂在同一 origin（协议+主机+端口相同，按路径分流）；如果前端 `app.example.com`、API `api.example.com`，即使都走同一个网关也仍然跨域，需要 CORS。
5. **隐藏后端 IP 不是绝对安全**
   源站 IP 可能通过 DNS 历史、证书透明日志等泄露；更有效的是安全组/防火墙只允许代理/CDN 回源 IP 访问后端，后端只监听内网或 `127.0.0.1`。
6. **反向代理不是“防攻击万能盾”**
   攻击流量仍会经过代理到达后端；后端的认证、授权、输入校验、参数化 SQL、限流、验证码、日志监控一样都不能少。

**常见误区速查**

| 误区 | 正确理解 |
|---|---|
| 反代就是负载均衡 | 反代是服务端代理角色；负载均衡是流量分发能力，可合并也可分开 |
| CDN 在反向代理后面 | CDN 通常在最前面（边缘反代/缓存），回源到源站反代 |
| 有统一入口就不会有单点 | 入口本身必须多副本高可用 |
| 隐藏真实 IP 就安全了 | 还需防火墙限制回源、应用自身安全防护 |
| 有了反代/CORS 就不需要鉴权 | CORS 与反代都不是身份认证；鉴权必须在网关/应用/服务层做 |
| 同源策略能防后端被攻击 | 同源策略是浏览器行为，只保护浏览器用户数据；curl/脚本不受限 |

---

## 7. 第 5 步：认证与鉴权全解析（重点）

先分清三个概念：

| 概念 | 回答的问题 | 例子 |
|---|---|---|
| **认证 Authentication** | 你是谁？ | 密码登录、验证码、JWT、mTLS |
| **授权 Authorization** | 你能干什么？ | 角色权限、OAuth scope、ACL |
| **审计 Auditing** | 你干了什么？ | 登录日志、操作日志、trace 追踪 |

HTTP 状态码语义：**401 Unauthorized = 未认证/认证失败**（应带 `WWW-Authenticate`）；**403 Forbidden = 已认证但无权限**。

### 7.1 密码 + Session / Cookie（传统 Web）

```text
1. 用户提交账号密码（必须走 HTTPS）
2. 服务端用哈希校验密码（bcrypt / scrypt / argon2id；绝不明文存储）
3. 校验通过 → 生成随机 Session ID（≥128 位）→ 存服务端（内存/Redis/DB），带 TTL
4. 响应 Set-Cookie: sid=xxxx; HttpOnly; Secure; SameSite=Lax; Path=/
5. 浏览器后续同域请求自动带 Cookie: sid=xxxx
6. 服务端查 Session → 得到用户 → 做授权
7. 退出登录：服务端删除 Session + 浏览器清除 Cookie
```

优点：

- 有状态，**可随时踢下线/吊销**；
- 只暴露随机 ID，不泄露业务信息；
- `HttpOnly` 让 JS 读不到 Cookie，降低 XSS 窃取风险。

注意：

- 多实例部署时 Session 要放共享存储（如 Redis），否则登录态不统一；
- **CSRF**：浏览器会自动带 Cookie，恶意站点可诱导请求。防护：`SameSite=Lax/Strict` + CSRF Token（同步器/双提交）+ 校验 `Origin`/`Referer`；
- Cookie 属性：`Secure`（只走 HTTPS）、`HttpOnly`（禁 JS 读取）、`SameSite`（限制跨站携带）、`Max-Age`/`Expires`（过期）、`Domain`/`Path`（作用域）。

### 7.2 JWT / Bearer Token（无状态令牌）

JWT 结构（三段，点分隔，Base64URL 编码，**不是加密，只是编码**）：

```text
header.payload.signature

header:    {"alg":"HS256","typ":"JWT"}
payload:   {"sub":"3","role":"reader","type":"access","iat":...,"jti":"...","exp":...}
signature: HMAC-SHA256(base64url(header) + "." + base64url(payload), secret)
```

登录流程：

```text
1. POST /login（账号密码）→ 服务端校验
2. 返回 access_token（短效，如 15~60 分钟）+ refresh_token（长效，如 7 天）
3. 浏览器后续请求带 Authorization: Bearer <access_token>
4. 服务端验签（签名正确、未过期、算法白名单、iss/aud/type 符合）
   → 无状态，不查库即可确定用户（也可按需查库校验用户状态）
5. access_token 过期 → 用 refresh_token 换新对（刷新令牌应可吊销/轮换）
6. 登出：吊销 refresh_token（access 过期前可配合黑名单/jti）
```

要点与坑：

- **签名算法白名单**：只接受预期算法（如 `HS256` 或 `RS256`），拒绝 `none` 与算法混淆攻击；
- **密钥管理**：HMAC 密钥不能泄露；多服务验签时优先非对称（私钥签、公钥验）；
- **不要放敏感信息**：payload 谁都能解码；
- **存储位置**：`localStorage` 易被 XSS 读取；更稳妥的是“access 放内存 + refresh 放 HttpOnly Cookie（配 CSRF 防护）”；移动端用 Keychain/Keystore；
- **吊销困难**：无状态换来了扩展性，代价是难即时失效；用短效 access + refresh 轮换 + 服务端黑名单/token 版本；
- 校验 `exp`（过期）、`nbf`（生效时间）、`iat`、`iss`（签发者）、`aud`（受众），允许少量时钟偏差；
- 登录接口要做限流/验证码/锁定，防爆破；bcrypt 等慢哈希本身拉高单次尝试成本。

Session vs JWT 对比：

| 维度 | Session + Cookie | JWT Bearer |
|---|---|---|
| 状态 | 服务端有状态 | 服务端无状态（验签即可） |
| 吊销 | 容易（删 Session） | 较难（需黑名单/短效） |
| 扩展性 | 需共享存储 | 天然适合多实例/微服务 |
| 浏览器携带 | 自动带 Cookie | JS 手动加 `Authorization` |
| 主要风险 | CSRF、XSS（若未 HttpOnly） | XSS 窃取 token、算法/密钥配置错误 |
| 跨端支持 | 浏览器友好 | API/移动端/服务间都友好 |

### 7.3 OAuth 2.0 与 OIDC（委托授权 / 第三方登录）

OAuth 2.0 解决“**让第三方应用在不知道我密码的情况下，获得我授权的一部分权限**”。四个角色：

```text
Resource Owner（用户）
Client（你的应用）
Authorization Server（授权服务器，如微信/GitHub/公司 SSO）
Resource Server（资源服务器，如 GitHub API）
```

现代推荐流程：**授权码 + PKCE（Authorization Code + PKCE）**

```text
1. Client 生成 code_verifier，算出 code_challenge；带 state 防 CSRF
2. 浏览器跳转 Authorization Server：
   /authorize?response_type=code&client_id=...&redirect_uri=...&scope=...&state=...&code_challenge=...
3. 用户在授权服务器登录并同意授权
4. 授权服务器重定向回 redirect_uri?code=...&state=...
5. Client 后端（back channel）用 code + code_verifier 换 token
6. 得到 access_token（+ OIDC 的 id_token / refresh_token）
7. Client 用 Bearer access_token 调资源服务器
```

- **Scope**：权限范围（如 `read:user`、`repo`）；
- **Implicit 流程已废弃**（token 直接暴露在 URL）；
- **Client Credentials**：机器对机器，无用户参与；
- **Device Code**：电视/CLI 等输入不便设备；
- **OIDC（OpenID Connect）= OAuth 2.0 + 身份层**：额外返回 `id_token`（JWT，含 `iss/sub/aud/exp/nonce`），并有 `/.well-known/openid-configuration` 与 JWKS 公钥端点；第三方登录（Google/GitHub/微信）本质就是它。

### 7.4 SSO 单点登录

一处登录，多个系统互认：

- **CAS**：企业内网常见，登录后带 ticket 回跳各应用校验；
- **SAML 2.0**：企业级 XML 断言，老牌 SSO；
- **OIDC**：现代主流，基于 OAuth2 + JWT。

核心角色：**IdP（身份提供方）** 统一认证，**SP（服务提供方）** 信任 IdP 的断言。单点登出（SLO）比单点登录复杂，很多系统只做到各应用本地登出。

### 7.5 MFA / 验证码 / 风控

- **MFA/2FA**：密码之外再加一种因素——TOTP（Google Authenticator，RFC 6238）、短信/邮箱验证码、WebAuthn/Passkey（公钥，抗钓鱼）、推送确认；
- **验证码**：图形/滑块/行为验证，防机器批量；
- **风控**：设备指纹、IP/地理位置异常、频次、登录失败次数、异常行为评分；
- **Step-up Auth**：敏感操作（改密码、提现）二次验证。

### 7.6 API Key 与 AK/SK 签名（开放 API / 服务间）

- **API Key**：请求头带 `X-API-Key: xxx`，简单但泄露即可用，适合低风险/服务端调用，配合 IP 白名单与限流；
- **AK/SK HMAC 签名**：用 Secret 对“方法 + 路径 + 参数 + 时间戳 + nonce”做 HMAC 签名，服务端验签；时间窗 + nonce 防重放。云厂商（AWS SigV4、阿里云、腾讯云）都类似。Secret 永不传输。

### 7.7 mTLS 双向证书认证

普通 HTTPS 只验证服务器证书；**mTLS** 还要求客户端出示证书（由内部 CA 签发）。常用于：

- 微服务之间（Service Mesh、零信任内网）；
- 合作伙伴/银行间高安全接口；
- 设备接入认证。

### 7.8 授权模型

| 模型 | 思路 | 例子 |
|---|---|---|
| ACL | 每个资源一份访问列表 | 文件权限、共享文档 |
| RBAC | 用户→角色→权限 | 本项目 admin / librarian / reader |
| ABAC | 按属性与策略判断 | 仅本人或同部门可看、仅工作时间可操作 |
| ReBAC | 按关系判断 | “文档所有者/协作者”关系图（Zanzibar） |
| OAuth Scope | 按令牌授权范围 | `read:user`、`repo` |

原则：**默认拒绝、最小权限、服务端强制校验**。前端隐藏按钮/路由守卫只是体验，不能当安全边界。

### 7.9 认证发生在哪一层？

| 位置 | 典型动作 |
|---|---|
| CDN/WAF | IP 封禁、Bot 识别、验证码、地域封禁 |
| API 网关 | 校验 JWT/API Key、限流、配额 |
| 应用中间件/依赖 | 解析用户、加载账号状态、RBAC 校验 |
| 业务服务 | 细粒度权限（仅本人可还书、仅馆员可改书） |
| 服务间 | mTLS、内部 JWT、服务网格身份 |

常见错误清单：

1. 只在网关校验，内部服务裸奔（应纵深防御）；
2. JWT 不校验 `exp`/`alg`/`aud`，或接受 `none`；
3. 把 `<script>...</script>`/`javascript:` 等未转义内容拼进页面（XSS 偷 token）；
4. Session Cookie 没加 `HttpOnly`/`Secure`/`SameSite`；
5. 把 CORS 当权限（CORS 只防浏览器跨源读，不防服务端/脚本）；
6. 日志打印完整 token/密码/身份证；
7. 密码用 MD5/SHA1 快哈希、无盐；
8. 无登录限流/失败锁定，可被撞库爆破；
9. 信任客户端传来的 `X-Forwarded-For`/`role` 字段；
10. 刷新令牌不过期、不轮换、不吊销。

### 7.10 认证方式选型速查

| 场景 | 推荐 |
|---|---|
| 传统多页 Web 后台 | Session + HttpOnly Cookie（或 BFF 模式），配 CSRF 防护 |
| SPA + 独立 API | 短期 JWT（内存）+ Refresh（HttpOnly Cookie），或 BFF 代理 |
| 手机 App | OAuth2/OIDC 授权码+PKCE，令牌放 Keychain/Keystore |
| 第三方登录 | OAuth2/OIDC（授权码 + PKCE） |
| 公司多系统 | SSO（OIDC/SAML/CAS）+ MFA |
| 开放 API | API Key 或 AK/SK 签名 + 限流 |
| 微服务内网 | mTLS / 内部 JWT / Service Mesh |
| 高敏操作 | MFA / Passkey / Step-up Auth |

---

## 8. 第 6 步：服务端内部处理

应用服务器（Uvicorn / Gunicorn / Node / PHP-FPM 等）负责监听端口、解析 HTTP，然后把请求交给 Web 框架。**通用原则：中间件是“管子”，路由和处理器在管子里。全局中间件先执行，然后才做路由匹配；认证/授权可能放在全局中间件里，也可能放在路由级依赖/拦截器里。**

### 8.1 请求在应用内的完整顺序

```text
客户端请求
  │
  ▼
最外层中间件（Middleware / Filter）        ← 请求 ID、访问日志、限流、CORS、安全头、压缩、全局鉴权
  ▼
内层中间件（全局中间件链）
  ▼
路由匹配（Method + Path → 找到处理器）       ← 找不到返回 404/405
  ▼
路由级中间件 / 依赖 / 拦截器                 ← 参数解析/校验、认证依赖、角色授权
  ▼
处理器 Handler / Controller / Endpoint      ← 业务逻辑 → 缓存 / DB / MQ / 外部服务
  ▼
生成响应（状态码 + 响应头 + 序列化）          ← 框架统一异常处理把异常转成错误响应
  ▼
按相反顺序回穿中间件（内层 → 外层）            ← 加安全头、X-Request-ID、压缩、记录耗时
  ▼
客户端
```

要点：

1. **全局中间件先于路由匹配执行**：它不知道最终会命中哪个接口，只能看到 method/path/headers。因此请求 ID、访问日志、CORS、限流、安全头、压缩适合放这里。
2. **路由匹配只负责“找处理器”**：`method + path` 匹配不到就返回 404/405；这时处理器级的认证依赖还没执行（但外层中间件已经运行，404 响应同样可以带请求 ID/安全头）。
3. **认证与授权的位置因框架/架构而异**：
   - 放在**全局中间件 / Filter / 网关**：在路由匹配前统一拦截（JWT 验签、登录态检查、API Key）；
   - 放在**路由级依赖 / 拦截器 / 装饰器**：先匹配路由，再认证/授权，最后进处理器（如 FastAPI 的 `Depends`、Spring 的 `HandlerInterceptor`、Gin 的路由组中间件、Laravel 的路由中间件）；
   - 常见做法是**混合**：网关/全局中间件做粗粒度认证（是否登录、token 是否有效），处理器或服务层做细粒度授权（是否本人、是否管理员、资源归属）。
4. **中间件可以短路**：CORS 预检、限流 429、WAF 拦截、强制 HTTPS 重定向都可以在中间件层直接返回响应，请求不会进入路由匹配和处理器。
5. **响应回穿是反方向**：处理器返回后，内层中间件先处理，外层中间件最后处理响应头/日志/压缩。
6. **框架细节有差异**：例如某些框架里“路由匹配”发生在 URL 解析阶段、路由级中间件之后；请求体解析、依赖解析、参数校验的先后也各不相同。但“外层中间件包住路由与处理器、响应逆序回穿”是共通模型。

一个常见顺序判断例子：

- 如果认证放在**全局中间件**：未登录访问不存在的路径，通常先返回 401（还没走到路由匹配）；
- 如果认证放在**路由级依赖/拦截器**：不存在的路径先返回 404；已存在但需要登录的路径才返回 401。

### 8.2 常见框架术语对照

| 概念 | 常见叫法 / 位置 | 典型用途 |
|---|---|---|
| 全局中间件 | Middleware / Filter / ASGI Middleware | 请求 ID、访问日志、CORS、限流、压缩、安全头 |
| 路由匹配 | Router / DispatcherServlet / URL Resolver | 按 method + path 找到处理器 |
| 路由级中间件 / 拦截器 | Route Middleware / HandlerInterceptor / `Depends` | 登录校验、角色权限、会话/依赖注入 |
| 处理器 | Handler / Controller / View / Endpoint | 业务逻辑、调用 DB/缓存/MQ |
| 统一异常处理 | Exception Handler / `@ControllerAdvice` / Error Middleware | 统一错误响应格式 |

### 8.3 常见工程问题

- **数据库**：连接池（复用连接、限制并发）、事务（ACID、隔离级别）、索引、慢查询、N+1、并发扣减库存（乐观锁/悲观锁/原子更新）。
- **缓存**：Redis 缓存热点数据（Cache-Aside、TTL、缓存穿透/击穿/雪崩）；缓存与 DB 一致性。
- **消息队列**：耗时/非核心动作异步化（发短信、写日志、生成报表），最终一致性。
- **外部调用**：超时、重试（只重试幂等操作 + 指数退避 + 抖动）、熔断、降级，避免雪崩。
- **可观测性**：`X-Request-ID`/trace-id 贯穿网关→服务→DB；结构化日志；指标（QPS、P99、错误率）；链路追踪（OpenTelemetry）。
- **微服务**：注册中心/服务发现、负载均衡、配置中心、限流熔断、灰度发布；能用模块化单体就别过早微服务。

> 一句话记忆：中间件是“进楼安检”，路由匹配是“找房间”，认证/授权是“进房间前查工牌”，处理器是“进去办事”，出门时按相反顺序再经过一遍。

---

## 9. 第 7 步：生成响应与原路返回

### 9.1 状态码速查

| 段 | 状态码 | 含义 |
|---|---|---|
| 2xx | 200 / 201 / 204 | 成功 / 已创建 / 无内容 |
| 3xx | 301 / 302 / 304 / 307 / 308 | 永久重定向 / 临时重定向 / 协商缓存未变 / 保持方法和Body的重定向 |
| 4xx | 400 / 401 / 403 / 404 / 409 / 422 / 429 | 参数错 / 未认证 / 无权限 / 不存在 / 冲突 / 校验失败 / 限流 |
| 5xx | 500 / 502 / 503 / 504 | 服务内部错 / 网关收到坏响应 / 不可用 / 网关超时 |

> 有些系统（如本项目）HTTP 统一返回 200，业务结果放在 `{code, msg, data}` 里。优点是前端统一处理方便；缺点是监控/网关/重试策略无法依赖 HTTP 语义。团队需明确约定。

### 9.2 常见响应头

| 头 | 作用 |
|---|---|
| `Content-Type: application/json; charset=utf-8` | 响应体类型 |
| `Content-Length` / `Transfer-Encoding: chunked` | 长度或分块传输 |
| `Content-Encoding: gzip/br` | 压缩算法 |
| `Cache-Control: max-age=3600, public` | 缓存策略（`private`/`no-store` 用于用户数据） |
| `ETag` / `Last-Modified` | 协商缓存；配合 `If-None-Match` 返回 304 |
| `Set-Cookie` | 下发 Cookie（Session/偏好） |
| `Location` | 重定向目标 |
| `Access-Control-Allow-Origin` 等 | CORS 响应头 |
| `Strict-Transport-Security` | HSTS，强制后续走 HTTPS |
| `Content-Security-Policy` | CSP，限制脚本/资源来源防 XSS |
| `X-Content-Type-Options: nosniff` | 禁止浏览器猜测 MIME |
| `X-Frame-Options: DENY` | 禁止被 iframe 嵌入（防点击劫持） |
| `X-Request-ID` | 请求追踪 ID |

### 9.3 返回路径与缓存

```text
应用进程 → 反向代理（压缩、缓存、改写头）
 → 负载均衡 → CDN 边缘（命中直接返回；未命中回源）
 → 客户端网络 → 浏览器
```

- CDN 一般只缓存 GET/HEAD 且 `Cache-Control` 允许缓存的响应；带 Cookie/Authorization 的动态响应要 `private`/`no-store`；
- `Vary` 头（如 `Vary: Accept-Encoding`、`Vary: Origin`）让缓存按指定头区分版本；
- 流式响应：分块传输（chunked）、SSE（`text/event-stream`）、WebSocket（`101 Switching Protocols` 后长连接双向通信）。

---

## 10. 第 8 步：浏览器渲染管线

### 10.1 收到响应先做什么

1. 处理 3xx 重定向（跟随 `Location`，注意保留/切换方法，防重定向循环）；
2. 按 `Cache-Control`/`ETag` 更新或使用缓存；
3. `304` 直接用本地缓存；
4. 检查 MIME 与安全策略（CSP、nosniff）；
5. 进入渲染流程。

### 10.2 渲染流水线

```text
HTML 字节 → 字符解码 → 词法/语法分析 → DOM 树
                                     ↘
CSS 字节 → CSSOM 树 ───────────────→ 渲染树（Render Tree）
JS 下载 → 解析/编译 → 执行（可改 DOM/CSSOM）→ Style → Layout → Paint → Composite → 屏幕像素
```

要点：

- **CSS 是渲染阻塞资源**（不加载完无法构建渲染树）；
- **普通 `<script>` 阻塞 HTML 解析**；`defer`（解析完按序执行）/`async`（下载完立即执行）/`type="module"` 可优化；
- **重排（Reflow）**：几何布局变化；**重绘（Repaint）**：颜色等外观变化；**合成（Composite）**：GPU 分层合成，性能最好；
- 关键指标：TTFB（首字节）、FCP（首次内容绘制）、LCP（最大内容绘制）、CLS（布局偏移）、INP（交互延迟）；
- 静态资源用内容哈希文件名 + 长缓存，快速迭代靠协商缓存或 CDN 刷新。

### 10.3 SPA 的“二次请求”

现代前后端分离（Vue/React）的首屏往往是：

```text
1. 浏览器 GET https://app.example.com/  → 返回极简 index.html（只有 <div id="app"> 和入口 JS）
2. 下载 main.js / vendor.js / CSS / 字体（CDN 缓存）
3. 执行 JS：createApp → 安装 Pinia/Router → 路由匹配 → 渲染登录页组件
4. 组件挂载后 axios/fetch 请求 /api/...（同源代理或跨域 CORS）
    → 带上 Authorization: Bearer 或 Cookie
5. 后端返回 JSON → 前端状态更新 → 组件重新渲染
6. 后续点击菜单通过 History API 切换路由，不再整页刷新，只发数据请求
```

所以“打开页面”可能包含两类请求：**文档/静态资源请求**（浏览器发起）与 **API 数据请求**（JS 发起）；后者才受 CORS、axios 拦截器、JWT 注入这些前端逻辑影响。

---

## 11. 第 9 步：异常与分支全链路

| 现象 | 最可能出问题的层 | 典型原因 |
|---|---|---|
| 域名打不开 / `NXDOMAIN` | DNS | 域名拼错、未备案、解析未生效 |
| 一直转圈 / 连接超时 | 网络/TCP | 防火墙丢包、服务未监听、路由不通 |
| `ERR_CONNECTION_REFUSED` | TCP | 端口没人监听、进程挂了 |
| 浏览器红字“证书不受信任/过期” | TLS | 证书过期、自签名、域名不匹配、系统时间错 |
| 一直重定向 | 应用/网关 | 重定向循环、登录态反复失效 |
| 401 / 登录过期 | 认证 | token 过期、缺 Cookie/Authorization |
| 403 / 无权限 | 授权/WAF | 角色不足、IP 被封、WAF 规则拦截 |
| 429 | 网关/应用 | 限流、防爆破 |
| 502 / 504 | 网关/反代 | 后端进程挂了 / 处理超时 |
| 控制台 CORS 报错 | 浏览器 CORS | 响应缺 `Access-Control-Allow-Origin` 或预检失败 |
| 接口 200 但页面空白 | 前端渲染 | JS 报错、数据字段不匹配、路由问题 |
| 首次慢、再次快 | 缓存/CDN | 首次回源、缓存未命中 |

重试原则：只对**幂等**请求（GET/HEAD、幂等 PUT/DELETE）自动重试；用指数退避 + 抖动；服务端要有幂等键（Idempotency-Key）防重复下单/扣款。

---

## 12. 本次实测数据

### 12.1 公网样本：`https://github.com/`

命令：

```bash
curl -sS -o /dev/null -w "http_code=%{http_code} http_version=%{http_version}\nremote_ip=%{remote_ip} remote_port=%{remote_port}\nssl_verify_result=%{ssl_verify_result}\ntime_namelookup=%{time_namelookup}s time_connect=%{time_connect}s time_appconnect=%{time_appconnect}s time_starttransfer=%{time_starttransfer}s time_total=%{time_total}s\n" https://github.com/
```

输出：

```text
http_code=200 http_version=2
remote_ip=20.205.243.166 remote_port=443
ssl_verify_result=0
time_namelookup=0.022027s time_connect=0.111969s time_appconnect=0.212859s
time_starttransfer=0.304326s time_total=0.807881s
```

解读：

- `http_code=200`、`http_version=2`：HTTP/2 成功；
- `remote_ip=20.205.243.166:443`：实际连接 IP；
- `ssl_verify_result=0`：证书校验通过（0 表示 OK）；
- `time_namelookup` 22ms：DNS 解析；
- `time_connect - time_namelookup` ≈ 90ms：TCP 握手；
- `time_appconnect - time_connect` ≈ 101ms：TLS 握手（TLS 1.3）；
- `time_starttransfer - time_appconnect` ≈ 91ms：发请求到收到首字节（含服务端处理与网络往返）；
- `time_total - time_starttransfer` ≈ 504ms：内容下载（本样本首页内容较多）。

### 12.2 本地样本：`11_fastapi_bookmgr`

| 请求 | 结果 | 耗时 |
|---|---|---|
| `GET http://127.0.0.1:5173/`（Vite 首页） | 200 | 15.8ms |
| `GET http://127.0.0.1:8000/health`（后端直连） | 200 | 2.2ms |
| `GET http://127.0.0.1:5173/api/books`（经代理，未带 token） | 401 | 18.3ms |
| `POST http://127.0.0.1:5173/api/auth/login`（经代理，reader01） | 200 | 223.3ms |

观察：

- 经 Vite 代理多一跳，但本机耗时仍只有十几毫秒；
- 登录 223ms 明显慢于其他接口：因为 `bcrypt` 校验默认 12 轮，属于**故意设计的慢**，用来抵御暴力破解——安全性与延迟的权衡。

---

## 13. 排查手册：按层定位问题

### 13.1 浏览器 DevTools（先看这里）

1. **Network 面板**：状态码、请求头/响应头、耗时瀑布（Queueing、DNS、Initial connection、SSL、Waiting TTFB、Content Download）、Preview/Response；
2. **Console**：JS 报错、CORS 报错、CSP 报错；
3. **Application**：Local Storage、Cookies、Cache Storage、Service Worker；
4. **Performance**：渲染性能、主线程任务、LCP/CLS；
5. **双击请求 → Timing**：对照是 DNS 慢、连接慢、TLS 慢还是服务端慢。

### 13.2 命令行工具

```bash
# DNS
dig +short example.com
dig +trace example.com

# 连接与 TLS
curl -v https://example.com/
curl -sS -o /dev/null -w "dns=%{time_namelookup} tcp=%{time_connect} tls=%{time_appconnect} ttfb=%{time_starttransfer} total=%{time_total}\n" https://example.com/
openssl s_client -connect example.com:443 -servername example.com -showcerts </dev/null

# 跳过 DNS 直连某 IP 测试（排查 DNS 问题）
curl -v --resolve example.com:443:1.2.3.4 https://example.com/

# 本机端口与进程
lsof -nP -iTCP:8000 -sTCP:LISTEN
```

### 13.3 排队式定位表

| 问题 | 先查 | 再查 |
|---|---|---|
| 域名解析不对 | `dig` / `/etc/hosts` / DNS 缓存 | DNS 服务商配置 |
| 连不上 | 服务是否监听、安全组/防火墙、端口 | `curl -v`、`telnet`/`nc` |
| 证书错误 | `curl -v`、证书有效期、域名 SAN | 中间证书链是否完整 |
| 502/504 | 后端进程存活、启动日志 | 超时设置、慢查询 |
| 401/403 | 请求头是否有 token/Cookie、是否过期 | 角色权限、WAF、CORS |
| 页面空白 | Console 报错、Network 失败请求 | 构建产物、路由、环境变量 |
| 慢 | Timing 分解（DNS/TLS/TTFB/下载） | 慢 SQL、缓存、外部调用 |

---

## 14. 安全清单

- **传输**：全站 HTTPS、HSTS、证书自动续期；禁用弱 TLS 版本与弱套件；
- **密码**：bcrypt/argon2id/scrypt 加盐慢哈希；登录限流、失败锁定、验证码、MFA；
- **会话/令牌**：短效 access + 可吊销 refresh；HttpOnly/Secure/SameSite Cookie；CSRF 防护；JWT 算法白名单与密钥轮换；
- **权限**：最小权限、默认拒绝、服务端强制校验、防 IDOR（越权访问他人资源）；
- **Web 漏洞**：参数化 SQL 防注入、输出转义 + CSP 防 XSS、校验 Origin 防 CSRF、文件上传校验、SSRF 白名单；
- **中间设施**：WAF、限流、DDoS 防护、正确配置可信代理头；
- **数据**：敏感字段加密/脱敏、日志不打印密码/token/身份证、备份与恢复演练；
- **供应链**：依赖漏洞扫描、锁版本、镜像签名；
- **可观测与审计**：请求 ID 全链路、登录/敏感操作审计日志、告警。

---

## 15. 一页速记（面试版）

```text
输入网址
 → URL 解析 / HSTS / 缓存
 → DNS（递归解析器 → 根 → TLD → 权威）得到 IP
 → TCP 三次握手（或 QUIC 1-RTT）
 → TLS 1.3 握手：证书校验 + 密钥协商（1-RTT）
 → HTTP 请求（Cookie / Authorization / Origin）
 → CDN → WAF → 负载均衡 → API 网关/反向代理
 → 认证（Session / JWT / OAuth2+OIDC / SSO / MFA / API Key / mTLS）
 → 授权（RBAC/ABAC/Scope）+ 业务处理（缓存/DB/MQ/事务）
 → 响应（状态码 + 头 + JSON/HTML + 压缩）
 → 原路返回，CDN 可能缓存
 → 浏览器解析、缓存、渲染（HTML→DOM、CSS→CSSOM、JS、Layout/Paint/Composite）
 → SPA 再发 API 请求（带 token/cookie）二次渲染
```

认证选型口诀：

- 传统 Web 后台 → **Session + HttpOnly Cookie + CSRF 防护**
- SPA + API → **短效 JWT + Refresh（HttpOnly）或 BFF**
- 第三方登录 / 委托授权 → **OAuth2 授权码 + PKCE / OIDC**
- 企业多系统 → **SSO（OIDC/SAML/CAS）+ MFA**
- 开放 API → **API Key / AK-SK 签名 + 限流**
- 内网微服务 → **mTLS / 内部 JWT / Service Mesh**

---

## 16. 附：对照本项目（110_fastapi_bookmgr）

把通用链路映射到你正在学的项目：

| 通用步骤 | 本项目对应 |
|---|---|
| 静态资源服务 | Vite dev server `127.0.0.1:5173`（生产为 Nginx 托管 `dist/`） |
| 反向代理 | `frontend/vite.config.js` 的 `server.proxy['/api']` → `http://localhost:8000` |
| CORS | `main.py` 的 `CORSMiddleware`，白名单 `localhost:5173` / `127.0.0.1:5173` |
| 请求追踪 | `RequestIDMiddleware` 生成 `X-Request-ID`，访问日志带 `rid` |
| 限流 | `RateLimitMiddleware` 内存滑动窗口（登录更严格） |
| 认证 | `security.py` bcrypt + JWT（HS256，`sub/role/type/iat/jti/exp`） |
| 认证依赖 | `dependencies.py` 的 `OAuth2PasswordBearer` + `get_current_user` |
| 授权 | `require_roles("admin", "librarian")`（RBAC） |
| 参数校验 | `schemas.py` 的 Pydantic 模型 |
| 业务与事务 | `services/*.py` 显式 `await db.commit()` |
| 数据层 | SQLAlchemy 2 async + aiomysql + MySQL `bookmgr` 库 |
| 统一响应 | `ResponseModel` 的 `{code, msg, data}` |
| 前端二次请求 | `src/api/request.js` axios `baseURL: '/api'`，拦截器注入 `Authorization: Bearer` |
| 前端渲染 | Vue 3 + Pinia + Vue Router + Element Plus，路由守卫按角色渲染菜单 |

对照说明：本项目用 `{code,msg,data}` + HTTP 200 表达业务结果（见 9.1 的利弊分析）；登录慢约 200ms 来自 bcrypt 12 轮（见 12.2）。
