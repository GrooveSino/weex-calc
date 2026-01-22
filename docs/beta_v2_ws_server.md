# Beta v2 WS Server 使用说明

## 目的

通过 WebSocket 对外提供 Beta v2 的结果，包括：
- 三个窗口的 beta / 相关性 / 残差 / 稳定性
- beta_final（EMA 平滑后）与原始值
- 可信度、权重模式与最新行情

另提供精简版接口，适合大量连接和低带宽场景（仅返回核心指标）。

服务端只读取数据库中的 `beta_v2` 表，不进行计算。
`beta_v2` 表由 `scripts/v2/beta_v2.py` 持续写入。

## 服务器端部署

### 1) 准备 32 位口令

推荐使用随机口令（>=32 字符），保存到仓库根目录 `keysecret`（支持多行，任一行匹配即可鉴权）：

```bash
# 方案 A：OpenSSL
openssl rand -hex 16 > keysecret

# 方案 B：Python
python - <<'PY'
import secrets
print(secrets.token_hex(16))
PY

# 保存到文件（追加一行）
python - <<'PY'
import secrets
with open('keysecret', 'a') as f:
    f.write(secrets.token_hex(16) + "\n")
PY

# 设置权限
chmod 600 keysecret
```

### 2) 启动服务

默认监听 `0.0.0.0:9021`：

```bash
python scripts/v2/beta_v2_ws_server.py \
  --db-path data/weex.db \
  --secret-path keysecret \
  --host 0.0.0.0 \
  --port 9021 \
  --rate-hz 5
```

参数说明：
- `--db-path`：SQLite 数据库路径（需要包含 `beta_v2` 表）
- `--secret-path`：口令文件路径（默认 `keysecret`）
- `--host` / `--port`：监听地址与端口
- `--rate-hz`：每连接最大请求频率（默认 5Hz）

注意：请先启动 `scripts/v2/beta_v2.py` 让其持续写入 `beta_v2`，否则 WS 会返回 `no_data`。

### 3) 启动精简版服务

精简版默认监听 `0.0.0.0:9022`：

```bash
python scripts/v2/beta_v2_ws_server_minimal.py \
  --db-path data/weex.db \
  --secret-path keysecret \
  --host 0.0.0.0 \
  --port 9022 \
  --rate-hz 5
```

### 3) 防火墙

确保服务器放行 9021 端口：

```bash
# ufw 示例
sudo ufw allow 9021/tcp
```

## 客户端使用

### 1) 请求格式

客户端每次发送一条 JSON 消息（任一行密钥命中即可）：

```json
{"auth":"<你的32位口令>"}
```

服务端验证通过后立即返回一次数据。若请求频率超过 5Hz，会返回 `rate_limited`。

### 5) 精简版返回格式（示例）

```json
{
  "ts": 1735900000.123,
  "summary": {
    "ts": 1735900000.100,
    "ts_iso": "2026-01-08T03:10:00+08:00",
    "beta_final": 0.52,
    "beta_final_raw": 0.50,
    "confidence": 0.78,
    "sigma_final": 0.00014
  }
}
```

### 2) 返回格式（示例）

```json
{
  "ts": 1735900000.123,
  "summary": {
    "ts": 1735900000.100,
    "ts_iso": "2026-01-08T03:10:00+08:00",
    "beta_final": 0.52,
    "beta_final_raw": 0.50,
    "confidence": 0.78,
    "weight_mode": "dynamic",
    "ema_alpha": 0.2,
    "weight_info": "2.0h: 0.60 * 0.51 | 1.0h: 0.30 * 0.49 | 0.5h: 0.10 * 0.55",
    "latest_prices": {
      "btc": {"price": 41800.1, "ts": 1735900000.1},
      "eth": {"price": 2280.3, "ts": 1735900000.1}
    }
  },
  "configs": [
    {
      "name": "保守",
      "window_hours": 2.0,
      "beta": 0.51,
      "correlation": 0.78,
      "alpha": 0.000001,
      "residual_std": 0.00014,
      "cov": 0.000002,
      "var_eth": 0.000004,
      "std_btc": 0.001,
      "std_eth": 0.002,
      "beta_std": 0.02,
      "beta_stable": true,
      "data_points": 400,
      "error": null,
      "updated_at": 1735900000.1,
      "updated_at_iso": "2026-01-08T03:10:00+08:00"
    }
  ]
}
```

### 3) 客户端示例（websocat）

```bash
websocat ws://<服务器IP>:9021 -1 <<< '{"auth":"<你的32位口令>"}'
```

### 4) 客户端示例（Python）

```python
import asyncio
import json
import websockets

async def fetch_once():
    uri = "ws://<服务器IP>:9021"
    async with websockets.connect(uri) as ws:
        await ws.send(json.dumps({"auth": "你的32位口令"}))
        resp = await ws.recv()
        print(resp)

asyncio.run(fetch_once())
```
