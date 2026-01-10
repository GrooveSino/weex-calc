# weex-calc

一组用于 Weex/Binance 数据采集、Beta 计算与可视化的工具集。

## 环境准备

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 脚本说明（scripts/）

### `scripts/append_db.py`
持续写入行情数据到 SQLite（用于 beta 计算的数据源）。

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

- `doc/beta_v1.md`：Beta v1 算法说明
- `doc/beta_v2.md`：Beta v2 算法说明
- `doc/beta_v2_full.md`：Beta v2 全流程说明（目标→机制→方案）
- `doc/beta_v2_ws_server.md`：Beta v2 WS 服务使用说明
- `doc/epsilon_note.md`：残差 ε 的作用与边界说明
