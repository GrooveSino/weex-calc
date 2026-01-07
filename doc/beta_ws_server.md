# Beta WS Server 使用说明

## 目的

通过 WebSocket 对外提供三组 Beta 与相关性数据（保守/平衡/激进），采用 32 位口令鉴权，按请求即时返回数据。
服务端读取 `beta_monitor` 写入的 `beta_results` 表，不直接计算。

## 服务器端部署

### 1) 准备 32 位口令

推荐使用随机口令（>=32 字符），保存到仓库根目录 `keysecret`：

```bash
# 方案 A：OpenSSL
openssl rand -hex 16 > keysecret

# 方案 B：Python
python - <<'PY'
import secrets
print(secrets.token_hex(16))
PY

# 保存到文件
python - <<'PY'
import secrets
with open('keysecret', 'w') as f:
    f.write(secrets.token_hex(16))
PY

# 设置权限
chmod 600 keysecret
```

### 2) 启动服务

默认监听 `0.0.0.0:9011`：

```bash
python scripts/beta_ws_server.py run \
  --db-path data/weex_ticks.db \
  --secret-path keysecret \
  --host 0.0.0.0 \
  --port 9011 \
  --rate-hz 5
```

也可以直接不带 `run`：

```bash
python scripts/beta_ws_server.py \
  --db-path data/weex_ticks.db \
  --secret-path keysecret \
  --host 0.0.0.0 \
  --port 9011 \
  --rate-hz 5
```

参数说明：

- `--db-path`：SQLite 数据库路径（需要包含 `ticks` 表）
- `--secret-path`：口令文件路径（默认 `keysecret`）
- `--host` / `--port`：监听地址与端口
- `--rate-hz`：每连接最大请求频率（默认 5Hz）

注意：请先启动 `scripts/beta_monitor.py` 让其持续写入 `beta_results`，否则 WS 会返回 `no_data`。

### 3) 防火墙

确保服务器放行 9011 端口：

```bash
# ufw 示例
sudo ufw allow 9011/tcp
```

## 客户端使用

### 1) 建立 WS 连接

服务地址示例：`ws://103.231.13.190:9011`

你需要先建立 WebSocket 连接，再发送 JSON 消息。

### 2) 请求格式

客户端每次发送一条 JSON 消息：

```json
{"auth":"<你的32位口令>"}
```

服务端验证通过后立即返回一次数据。若请求频率超过 5Hz，会返回 `rate_limited`。

### 3) 返回格式（示例）

```json
{
  "ts": 1735900000.123,
  "configs": [
    {
      "name": "保守",
      "emoji": "🐢",
      "window_hours": 2.0,
      "refresh_interval": 30,
      "beta": 0.33,
      "correlation": 0.65,
      "beta_ok": true,
      "beta_stable": true,
      "data_points": 491,
      "error": null,
      "updated_at": 1735900000.123,
      "updated_at_iso": "2026-01-03T01:23:20+08:00"
    },
    {
      "name": "平衡",
      "emoji": "⚖️",
      "window_hours": 1.0,
      "refresh_interval": 10,
      "beta": 0.29,
      "correlation": 0.61,
      "beta_ok": true,
      "beta_stable": true,
      "data_points": 249,
      "error": null,
      "updated_at": 1735900000.123,
      "updated_at_iso": "2026-01-03T01:23:20+08:00"
    },
    {
      "name": "激进",
      "emoji": "🚀",
      "window_hours": 0.5,
      "refresh_interval": 1,
      "beta": 0.41,
      "correlation": 0.70,
      "beta_ok": true,
      "beta_stable": true,
      "data_points": 116,
      "error": null,
      "updated_at": 1735900000.123,
      "updated_at_iso": "2026-01-03T01:23:20+08:00"
    }
  ]
}
```

### 4) 客户端发送示例

#### 方式 A：命令行（websocat）

建立连接并发送一次请求：

```bash
websocat ws://103.231.13.190:9011 -1 <<< '{"auth":"<你的32位口令>"}'
```

持续请求（每 0.2s 一次，5Hz）：

```bash
while true; do
  websocat ws://103.231.13.190:9011 -1 <<< '{"auth":"<你的32位口令>"}'
  sleep 0.2
done
```

#### 方式 B：Python 客户端

```python
import asyncio
import json
import websockets

async def fetch_once():
    uri = "ws://103.231.13.190:9011"
    async with websockets.connect(uri) as ws:
        await ws.send(json.dumps({"auth": "你的32位口令"}))
        resp = await ws.recv()
        print(resp)

asyncio.run(fetch_once())
```

如果你想持续请求（5Hz），可以这样写：

```python
import asyncio
import json
import time
import websockets

async def poll_forever():
    uri = "ws://103.231.13.190:9011"
    while True:
        async with websockets.connect(uri) as ws:
            await ws.send(json.dumps({"auth": "你的32位口令"}))
            resp = await ws.recv()
            print(resp)
        await asyncio.sleep(0.2)  # 5Hz

asyncio.run(poll_forever())
```

#### 方式 C：Node.js 客户端

```js
import WebSocket from "ws";

const ws = new WebSocket("ws://103.231.13.190:9011");
ws.on("open", () => {
  ws.send(JSON.stringify({ auth: "你的32位口令" }));
});
ws.on("message", (data) => {
  console.log(data.toString());
  ws.close();
});
```

### 5) 测试连接

```bash
websocat ws://103.231.13.190:9011 -1 <<< '{"auth":"<你的32位口令>"}'
```

## 数据依赖

- 数据库 `ticks` 表需要包含：
  - `symbol`（BTCUSDT / ETHUSDT）
  - `timestamp`（UNIX 秒）
  - `price`（浮点）
- 数据库 `beta_results` 表由 `beta_monitor` 自动创建并写入（WS 只读）。

## 限频策略

- 每连接每次请求至少间隔 `1/5` 秒
- 过频请求会收到：

```json
{"error":"rate_limited","retry_after":0.12}
```

## 注意事项

- `keysecret` 已被 `.gitignore` 忽略，不会进入仓库
- 当前使用明文 ws（未启用 TLS）
