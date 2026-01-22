#!/usr/bin/env python3
"""Minimal beta v2 HTTP client (rich loop)."""

import json
import time
from pathlib import Path
from urllib.request import Request, urlopen

from rich import box
from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.text import Text

SERVER = "https://grve.me/api/minimal"
SECRET_PATH = Path("keysecret")
INTERVAL_SEC = 0.5

console = Console()


def load_secret(path: Path) -> str:
    lines = [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not lines:
        raise RuntimeError("keysecret is empty")
    return lines[0]


def fetch_payload(secret: str) -> dict:
    req = Request(SERVER, headers={"X-Auth": secret})
    with urlopen(req, timeout=3) as resp:
        data = resp.read().decode("utf-8")
    return json.loads(data)


def render_summary(payload: dict) -> Table:
    summary = payload.get("summary") or {}
    table = Table(
        title="Beta v2 Minimal (HTTP)",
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
    table.add_row("epsilon_final", str(summary.get("epsilon_final")))
    table.add_row("sigma_final", str(summary.get("sigma_final")))
    table.add_row("ts_iso", str(summary.get("ts_iso")))
    return table


def render_header(request_no: int, delta: float | None, status: str) -> Text:
    header = Text(f"第 {request_no} 次请求", style="bold cyan")
    header.append(f"  状态: {status}", style="green" if status == "ok" else "red")
    if delta is not None:
        header.append(f"  间隔: {delta:.3f}s", style="dim")
    return header


def poll_forever() -> None:
    request_no = 0
    last_ts = None
    secret = load_secret(SECRET_PATH)
    with Live(console=console, refresh_per_second=10, screen=False) as live:
        while True:
            request_no += 1
            now = time.time()
            delta = None if last_ts is None else now - last_ts
            last_ts = now
            try:
                payload = fetch_payload(secret)
            except Exception as exc:  # noqa: BLE001
                header = render_header(request_no, delta, "error")
                body = Text(f"请求失败: {exc}")
                layout = Table.grid(padding=(0, 1))
                layout.add_row(header)
                layout.add_row(body)
                live.update(layout)
            else:
                status = "ok" if payload.get("summary") else "invalid"
                header = render_header(request_no, delta, status)
                if status == "invalid":
                    body = Text(str(payload))
                    layout = Table.grid(padding=(0, 1))
                    layout.add_row(header)
                    layout.add_row(body)
                    live.update(layout)
                else:
                    summary = render_summary(payload)
                    layout = Table.grid(padding=(0, 1))
                    layout.add_row(header)
                    layout.add_row(summary)
                    live.update(layout)
            time.sleep(INTERVAL_SEC)


if __name__ == "__main__":
    poll_forever()
