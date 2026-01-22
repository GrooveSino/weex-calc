# Tampermonkey

这个目录包含 Tampermonkey 脚本与本地写库服务（Node.js）。所有使用说明集中在此文档。

## 目录内容

- `weex-market-float.user.js`：在交易所页面读取 DOM 价格并上报。
- `dom_collector/`：本地 HTTP 服务，接收 tick 并写入 SQLite。

## 快速开始（本地 Node）

1) 准备配置

```bash
cd scripts/tampermonkey/dom_collector
cp config.example.json config.json
```

2) 安装依赖并启动

```bash
npm install
CONFIG_PATH=./config.json node server.js
```

服务默认监听 `http://host:port`，写入 `config.json` 里的 `dbPath`。

如果你使用 pnpm，会遇到 sqlite3 的构建脚本被阻止，请先执行：

```bash
pnpm approve-builds
pnpm rebuild sqlite3
```

## Tampermonkey 脚本安装与配置

1) Tampermonkey 新建脚本，内容为 `weex-market-float.user.js`。
2) 修改脚本顶部 `CONFIG.endpoint` 与 `CONFIG.statusEndpoint` 指向你的服务地址。

如果 Chromium 在 Docker 内，浏览器里的 `localhost` 不是宿主机：

- 推荐直接填写宿主机 IP（例如 `http://172.17.0.1:9876/tick`）
- 或配置 `host.docker.internal` 后使用该域名

## 数据格式

服务端接收 `POST /tick`：

```json
{"symbol":"BTCUSDT","price":41800.1,"ts_ms":1735900000123}
```

状态接口 `GET /status` 可查看写入计数。

## UI 提示

脚本浮窗内有 Start/Stop 按钮用于开关上报，并显示 DB URL 标签。
