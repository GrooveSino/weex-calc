import asyncio
import json
import time
import websockets

from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich import box
from rich.text import Text


console = Console()
age_history: dict[str, list[float]] = {}


def is_valid_response(payload: dict) -> bool:
    if not isinstance(payload, dict):
        return False
    if payload.get("error"):
        return False
    configs = payload.get("configs")
    if not isinstance(configs, list) or not configs:
        return False
    for item in configs:
        if not isinstance(item, dict):
            return False
        if item.get("error"):
            return False
    return True


def render_summary(payload: dict) -> Table:
    summary = payload.get("summary") or {}
    table = Table(
        title="Beta v2 Summary",
        show_header=True,
        header_style="bold magenta",
        box=box.SIMPLE,
        show_lines=False,
    )
    table.add_column("字段", style="bold white")
    table.add_column("值", justify="right")

    table.add_row("beta_final", str(summary.get("beta_final")))
    table.add_row("beta_final_raw", str(summary.get("beta_final_raw")))
    table.add_row("confidence", str(summary.get("confidence")))
    table.add_row("weight_mode", str(summary.get("weight_mode")))
    table.add_row("ema_alpha", str(summary.get("ema_alpha")))
    table.add_row("ts_iso", str(summary.get("ts_iso")))
    latest = summary.get("latest_prices") or {}
    btc = latest.get("btc") or {}
    eth = latest.get("eth") or {}
    table.add_row("btc_price", str(btc.get("price")))
    table.add_row("btc_ts", str(btc.get("ts")))
    table.add_row("eth_price", str(eth.get("price")))
    table.add_row("eth_ts", str(eth.get("ts")))

    return table


def render_configs(payload: dict, request_ts: float) -> Table:
    table = Table(
        title="Beta v2 Configs",
        show_header=True,
        header_style="bold magenta",
        box=box.ROUNDED,
        show_lines=False,
    )
    table.add_column("配置", style="bold white")
    table.add_column("Beta", justify="right")
    table.add_column("相关性", justify="right")
    table.add_column("稳定", justify="center")
    table.add_column("数据点", justify="right")
    table.add_column("更新时间", justify="right")

    for cfg in payload.get("configs", []):
        beta = cfg.get("beta")
        corr = cfg.get("correlation")
        stable = cfg.get("beta_stable")
        points = cfg.get("data_points")
        updated = cfg.get("updated_at_iso", "")
        updated_ts = cfg.get("updated_at")
        age_text = ""
        if isinstance(updated_ts, (int, float)):
            age = max(0.0, request_ts - float(updated_ts))
            key = cfg.get("name") or "unknown"
            age_history.setdefault(key, []).append(age)
            age_text = f"{age:.3f}s"
        table.add_row(
            f"{cfg.get('name', '')}",
            "" if beta is None else f"{beta:.6f}",
            "" if corr is None else f"{corr:.6f}",
            "是" if stable else "否" if stable is not None else "",
            "" if points is None else str(points),
            f"{updated} ({age_text})" if age_text else updated,
        )

    return table


def build_layout(header: Text, summary: Table, configs: Table) -> Table:
    layout = Table.grid(padding=(0, 1))
    layout.add_row(header)
    layout.add_row(summary)
    layout.add_row(configs)
    return layout


async def poll_forever():
    uri = "ws://103.231.13.190:9021"
    request_no = 0
    last_ts = None
    async with websockets.connect(uri) as ws:
        with Live(
            console=console, refresh_per_second=10, screen=False, transient=False
        ) as live:
            while True:
                request_no += 1
                now = time.time()
                delta = None if last_ts is None else now - last_ts
                last_ts = now
                await ws.send(json.dumps({"auth": "REDACTED_CREDENTIAL"}))
                resp = await ws.recv()
                try:
                    payload = json.loads(resp)
                except json.JSONDecodeError:
                    delta_text = "" if delta is None else f"  间隔: {delta:.3f}s"
                    header = Text(
                        f"第 {request_no} 次请求  状态: invalid{delta_text}",
                        style="red",
                    )
                    body = Text(f"原始响应: {resp}")
                    layout = Table.grid(padding=(0, 1))
                    layout.add_row(header)
                    layout.add_row(body)
                    live.update(layout)
                else:
                    status = "ok" if is_valid_response(payload) else "invalid"
                    header = Text(f"第 {request_no} 次请求", style="bold cyan")
                    header.append(
                        f"  状态: {status}", style="green" if status == "ok" else "red"
                    )
                    if delta is not None:
                        header.append(f"  间隔: {delta:.3f}s", style="dim")
                    if status == "invalid":
                        if payload.get("error"):
                            header.append(
                                f"  原因: {payload.get('error')}", style="red"
                            )
                        live.update(build_layout(header, Table(), Table()))
                    else:
                        summary = render_summary(payload)
                        configs = render_configs(payload, request_ts=now)
                        live.update(build_layout(header, summary, configs))
                await asyncio.sleep(0.2)


try:
    asyncio.run(poll_forever())
except KeyboardInterrupt:
    if age_history:
        console.print("\n平均时效性:", style="bold yellow")
        for name, ages in age_history.items():
            if not ages:
                console.print(f"  {name}: 无数据", style="yellow")
                continue
            avg_age = sum(ages) / len(ages)
            console.print(f"  {name}: {avg_age:.3f}s", style="yellow")
    else:
        console.print("\n平均时效性: 无数据", style="bold yellow")
