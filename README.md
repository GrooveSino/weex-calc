# weex-calc

一组用于 Weex/Binance 数据采集、Beta 计算与可视化的工具集。

## 环境准备

```bash
git submodule update --init --recursive
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

## 启动 Beta v2

Beta v2 使用 `data/weex.db` 中的 BTC/ETH 行情数据。先启动公开行情采集器，再启动计算和网页界面；不需要提供 WEEX API Key，也不会发起交易。

```bash
# 终端一：在项目根目录启动行情采集（需先初始化 vendor 子模块）
git submodule update --init --recursive
cd vendor/weex-autotrade
uv sync
uv run ./weex market collect --db-path ../../data/weex.db

# 终端二：回到项目根目录，启动 Beta v2
python scripts/v2/beta_v2.py --host 127.0.0.1 --port 5888
```

浏览器打开 `http://127.0.0.1:5888`。首次启动时需要等待行情积累；数据不足时界面不会显示可用的 Beta。只运行界面也可以，但没有行情数据库时不会产生有效计算结果。

## 本地凭据

- 用 `cp .env.example .env` 创建本地配置，只在需要调用私有接口时填写新签发的 WEEX 凭据。
- 运行 Beta WebSocket 示例客户端前，在当前 shell 中设置 `BETA_WS_AUTH_TOKEN`。客户端从进程环境读取该值。
- Beta 服务端从 `--secret-path` 指定的本地 `keysecret` 文件读取认证值。每行一个，至少 32 个字符。客户端和服务端使用同一个新认证值。
- 用户脚本分发器从 `scripts/tampermonkey/scriptTransfer/latest/weex.user.js` 读取本地构建产物。部署时提供不含凭据的构建产物。

## 脚本说明（scripts/）

### `vendor/weex-autotrade`
WEEX API 客户端子模块。生产环境使用它的 `weex market collect` 命令订阅 BTC/ETH
公共 WebSocket 行情，每秒写入 `data/weex.db`，默认只保留最近 12 小时；不再依赖浏览器或 Tampermonkey。

### `scripts/append_db.py`
旧的行情入库脚本，仅保留用于历史兼容，不是当前生产数据源。

### `scripts/v1/beta_v1.py`
多窗口 TUI 监控（保守/平衡/激进）实时显示 beta 与相关性。

### `scripts/v2/beta_v2.py`
Beta v2 监控（动态权重 + EMA + Web 仪表盘）。

### `scripts/v2/get_v2_ws_get.py`
Beta v2 WS 客户端（请求并以 TUI 显示数据）。

### `scripts/v2/report_beta_v2_stability.py`
Beta v2 稳定性统计报告（用于阈值评估）。

### `scripts/v1/beta_v1_ws_server.py`
通过 WebSocket 提供 beta/相关性数据（鉴权 + 限频）。

### `scripts/v2/beta_v2_ws_server.py`
通过 WebSocket 提供 beta_v2 数据（鉴权 + 限频）。

### `scripts/check_timezone.sh`
检查系统时区设置（用于确认 CST/UTC+8）。

### `scripts/verify_timestamps.py`
验证 ticks 表的时间戳连续性与覆盖范围。

## 文档

- `docs/beta_v1.md`：Beta v1 算法说明
- `docs/beta_v2.md`：Beta v2 算法说明
- `docs/beta_v2_full.md`：Beta v2 全流程说明（目标→机制→方案）
- `docs/beta_v2_ws_server.md`：Beta v2 WS 服务使用说明
- `docs/epsilon_note.md`：残差 ε 的作用与边界说明

## 端口一览

| 服务 | 默认端口 | 协议 | 说明 |
| --- | --- | --- | --- |
| `scripts/v2/beta_v2.py` | 5888 | HTTP | Beta v2 Web 仪表盘、`/api/state` 与 `/api/v1/hedge-ratio` |
| `scripts/v2/ws/beta_v2_ws_server.py` | 9021 | WS | Beta v2 全量 WS |
| `scripts/v2/ws/beta_v2_ws_server_minimal.py` | 9022 | WS | Beta v2 Minimal WS |
| `scripts/v2/https/beta_v2_https_server_minimal.py` | 9030 | HTTP | Beta v2 Minimal HTTP（可由 Nginx 反代成 HTTPS） |
| `scripts/v1/beta_v1_ws_server.py` | 9011 | WS | Beta v1 WS |
| `scripts/tampermonkey/dom_collector/server.js` | 9876 | HTTP | 旧 DOM 行情写库服务（云服务器已停用） |

### Beta 对冲比例 API

`GET /api/v1/hedge-ratio` 是供自动化服务使用的稳定、只读接口。线上地址为
`https://weex.grve.me/beta/api/v1/hedge-ratio`，不缓存响应。

- `ratio.btc_long = 1.0`，`ratio.eth_short = ratio.beta`。
- `allocation` 是上述比例归一化后的资金权重，可直接用于固定总名义金额的拆分。
- 消费方仅可在 HTTP 200 且 `usable=true` 时使用该比例。
- 数据超过 10 秒或置信度低于阈值时仍返回 HTTP 200，但 `usable=false`。
- Beta、时间戳或置信度不可用时返回 HTTP 503；不得静默回退到 `1:1`。
