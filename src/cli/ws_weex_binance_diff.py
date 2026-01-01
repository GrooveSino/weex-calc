#!/usr/bin/env python3
import asyncio
import json
import os
import random
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.table import Table
import typer

from src.core import create_ssl_context, load_env_file, strip_proxy_env, ws_connect

WEEX_PUBLIC_WS_URL = "wss://ws-spot.weex.com/v2/ws/public"
BINANCE_PUBLIC_WS_URL = "wss://stream.binance.com:9443/ws"
BASE_SYMBOLS = ["BTCUSDT", "ETHUSDT"]
WEEX_SYMBOLS = ["BTCUSDT_SPBL", "ETHUSDT_SPBL"]
WEEX_DEPTH_LEVEL = 15
NO_PROXY_HOSTS = "ws-spot.weex.com,stream.binance.com"

console = Console()
app = typer.Typer(add_completion=False)


@dataclass
class TickerPoint:
    symbol: str
    price: float
    ts: float
    bid: float = 0.0
    ask: float = 0.0


@dataclass
class DiffPoint:
    symbol: str
    ts: float
    weex_price: float
    binance_mid: float
    diff_abs: float
    diff_pct: float
    time_delta: float


class DiffStore:
    def __init__(self, symbols: list, window_seconds: float, threshold_pct: float):
        self.symbols = symbols
        self.window_seconds = window_seconds
        self.threshold_pct = threshold_pct
        self.latest_weex = {}
        self.latest_binance = {}
        self.compare_records = []
        self.all_records = []
        self.large_compare = []

    def _build_record(self, w: TickerPoint, b: TickerPoint) -> DiffPoint | None:
        time_delta = abs(w.ts - b.ts)
        if time_delta > self.window_seconds:
            return None
        binance_mid = (b.bid + b.ask) / 2.0 if b.bid and b.ask else b.price
        diff_abs = w.price - binance_mid
        diff_pct = (diff_abs / binance_mid) * 100.0 if binance_mid else 0.0
        return DiffPoint(
            symbol=w.symbol,
            ts=w.ts,
            weex_price=w.price,
            binance_mid=binance_mid,
            diff_abs=diff_abs,
            diff_pct=diff_pct,
            time_delta=time_delta,
        )

    def update_weex(self, point: TickerPoint) -> None:
        self.latest_weex[point.symbol] = point
        b = self.latest_binance.get(point.symbol)
        if not b:
            return
        record = self._build_record(point, b)
        if not record:
            return
        self.compare_records.append(record)
        if abs(record.diff_pct) >= self.threshold_pct:
            self.large_compare.append(record)

    def update_binance(self, point: TickerPoint) -> None:
        self.latest_binance[point.symbol] = point
        w = self.latest_weex.get(point.symbol)
        if not w:
            return
        record = self._build_record(w, point)
        if not record:
            return
        self.all_records.append(record)


def print_snapshot(store: DiffStore) -> None:
    table = Table(title="WEEX vs BINANCE (latest snapshot)", show_header=True, header_style="bold cyan")
    table.add_column("Symbol", style="bold white")
    table.add_column("Weex Mid", justify="right")
    table.add_column("Weex TS", justify="right")
    table.add_column("Binance Mid", justify="right")
    table.add_column("Binance TS", justify="right")
    table.add_column("Diff Abs", justify="right")
    table.add_column("Diff %", justify="right")
    table.add_column("Delta(s)", justify="right")

    for symbol in store.symbols:
        w = store.latest_weex.get(symbol)
        b = store.latest_binance.get(symbol)
        weex_ts = datetime.fromtimestamp(w.ts).isoformat(timespec="seconds") if w else ""
        binance_ts = datetime.fromtimestamp(b.ts).isoformat(timespec="seconds") if b else ""
        diff_abs = _diff_abs(store, symbol)
        diff_pct = _diff_pct(store, symbol)
        time_delta = _time_delta(store, symbol)

        if time_delta is None:
            row_style = "yellow"
        elif store.window_seconds > 0 and time_delta > store.window_seconds:
            row_style = "red"
        else:
            row_style = "green"

        table.add_row(
            symbol,
            "" if w is None else f"{w.price:.8f}",
            weex_ts,
            "" if b is None else f"{_binance_mid(store, symbol):.8f}",
            binance_ts,
            "" if diff_abs is None else f"{diff_abs:.8f}",
            "" if diff_pct is None else f"{diff_pct:.6f}",
            "" if time_delta is None else f"{time_delta:.3f}",
            style=row_style,
        )

    console.print(table)


def _binance_mid(store: DiffStore, symbol: str):
    b = store.latest_binance.get(symbol)
    if not b:
        return None
    if b.bid and b.ask:
        return round((b.bid + b.ask) / 2.0, 8)
    return b.price


def _diff_abs(store: DiffStore, symbol: str):
    w = store.latest_weex.get(symbol)
    bmid = _binance_mid(store, symbol)
    if not w or bmid is None:
        return None
    return round(w.price - bmid, 8)


def _diff_pct(store: DiffStore, symbol: str):
    w = store.latest_weex.get(symbol)
    bmid = _binance_mid(store, symbol)
    if not w or bmid is None or bmid == 0:
        return None
    return round(((w.price - bmid) / bmid) * 100.0, 6)


def _time_delta(store: DiffStore, symbol: str):
    w = store.latest_weex.get(symbol)
    b = store.latest_binance.get(symbol)
    if not w or not b:
        return None
    return round(abs(w.ts - b.ts), 3)


def normalize_symbol(symbol: str) -> str:
    if not symbol:
        return symbol
    if symbol.endswith("_SPBL"):
        return symbol.replace("_SPBL", "")
    return symbol


def parse_weex_payload(payload: dict) -> TickerPoint | None:
    data_list = payload.get("data") or []
    if not data_list:
        return None
    item = data_list[0]
    symbol = normalize_symbol(item.get("symbol"))
    asks = item.get("asks") or []
    bids = item.get("bids") or []

    best_ask = None
    for ask in asks:
        try:
            price = float(ask.get("price"))
            size = float(ask.get("size", 0))
        except Exception:
            continue
        if size <= 0:
            continue
        if best_ask is None or price < best_ask:
            best_ask = price

    best_bid = None
    for bid in bids:
        try:
            price = float(bid.get("price"))
            size = float(bid.get("size", 0))
        except Exception:
            continue
        if size <= 0:
            continue
        if best_bid is None or price > best_bid:
            best_bid = price

    if best_bid is None or best_ask is None:
        return None
    mid = (best_bid + best_ask) / 2.0
    return TickerPoint(symbol=symbol, price=mid, ts=time.time(), bid=best_bid, ask=best_ask)


def parse_binance_payload(payload: dict) -> TickerPoint | None:
    symbol = payload.get("s")
    bid = payload.get("b")
    ask = payload.get("a")
    try:
        bid_val = float(bid)
        ask_val = float(ask)
    except Exception:
        return None
    mid = (bid_val + ask_val) / 2.0
    return TickerPoint(symbol=symbol, price=mid, ts=time.time(), bid=bid_val, ask=ask_val)


async def weex_loop(ws_url: str, symbols: list, store: DiffStore) -> None:
    ssl_context = create_ssl_context()
    headers = {"User-Agent": "weex-calc/1.0"}

    async def handle_connection() -> None:
        async with ws_connect(ws_url, ssl_context, extra_headers=headers, ping_interval=None) as ws:
            for symbol in symbols:
                channel = f"depth.{symbol}.{WEEX_DEPTH_LEVEL}"
                await ws.send(json.dumps({"event": "subscribe", "channel": channel}, ensure_ascii=False))

            while True:
                msg = await ws.recv()
                try:
                    payload = json.loads(msg)
                except json.JSONDecodeError:
                    continue

                if payload.get("event") == "ping":
                    await ws.send(json.dumps({"event": "pong", "time": payload.get("time")}, ensure_ascii=False))
                    continue

                if payload.get("event") in ("subscribed", "unsubscribed", "error", "connected"):
                    console.print(f"[yellow]weex info[/yellow]: {json.dumps(payload, ensure_ascii=False)}")
                    continue

                if payload.get("event") != "payload":
                    continue

                point = parse_weex_payload(payload)
                if not point or point.symbol not in store.symbols:
                    continue
                store.update_weex(point)
                print_snapshot(store)

    while True:
        reconnect_after = random.randint(3 * 3600, 5 * 3600)
        try:
            await asyncio.wait_for(handle_connection(), timeout=reconnect_after)
        except Exception as exc:
            console.print(f"[red]weex connection error[/red]: {exc}")
            await asyncio.sleep(5)


async def binance_loop(ws_url: str, symbols: list, store: DiffStore) -> None:
    ssl_context = create_ssl_context()

    async def handle_connection() -> None:
        async with ws_connect(ws_url, ssl_context, ping_interval=None) as ws:
            for symbol in symbols:
                channel = f"{symbol.lower()}@bookTicker"
                await ws.send(json.dumps({"method": "SUBSCRIBE", "params": [channel], "id": 1}))

            while True:
                msg = await ws.recv()
                try:
                    payload = json.loads(msg)
                except json.JSONDecodeError:
                    continue

                if "result" in payload or "id" in payload:
                    console.print(f"[yellow]binance info[/yellow]: {json.dumps(payload, ensure_ascii=False)}")
                    continue

                if payload.get("s") not in symbols:
                    continue

                point = parse_binance_payload(payload)
                if not point:
                    continue
                store.update_binance(point)

    while True:
        reconnect_after = random.randint(3 * 3600, 5 * 3600)
        try:
            await asyncio.wait_for(handle_connection(), timeout=reconnect_after)
        except Exception as exc:
            console.print(f"[red]binance connection error[/red]: {exc}")
            await asyncio.sleep(5)


def write_report(store: DiffStore, output_prefix: str) -> None:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = Path("outputs") / "diff" / output_prefix
    out_dir.mkdir(parents=True, exist_ok=True)
    all_path = out_dir / f"{output_prefix}_{timestamp}_all.csv"
    compare_path = out_dir / f"{output_prefix}_{timestamp}_compare.csv"

    header = [
        "ts",
        "window_s",
        "BTC_weex_mid",
        "BTC_binance_mid",
        "BTC_diff_abs",
        "BTC_diff_pct",
        "ETH_weex_mid",
        "ETH_binance_mid",
        "ETH_diff_abs",
        "ETH_diff_pct",
    ]

    def row_for(r: DiffPoint) -> list:
        is_btc = r.symbol == "BTCUSDT"
        is_eth = r.symbol == "ETHUSDT"
        return [
            datetime.fromtimestamp(r.ts).isoformat(),
            f"{r.time_delta:.3f}",
            f"{r.weex_price:.8f}" if is_btc else "",
            f"{r.binance_mid:.8f}" if is_btc else "",
            f"{r.diff_abs:.8f}" if is_btc else "",
            f"{r.diff_pct:.6f}" if is_btc else "",
            f"{r.weex_price:.8f}" if is_eth else "",
            f"{r.binance_mid:.8f}" if is_eth else "",
            f"{r.diff_abs:.8f}" if is_eth else "",
            f"{r.diff_pct:.6f}" if is_eth else "",
        ]

    all_lines = [",".join(header)]
    for r in store.all_records:
        all_lines.append(",".join(row_for(r)))
    all_path.write_text("\n".join(all_lines), encoding="utf-8")
    console.print(f"[green]wrote[/green] {all_path}")

    compare_lines = [",".join(header)]
    for r in store.compare_records:
        compare_lines.append(",".join(row_for(r)))
    compare_path.write_text("\n".join(compare_lines), encoding="utf-8")
    console.print(f"[green]wrote[/green] {compare_path}")


def write_plot(store: DiffStore, output_prefix: str) -> Path | None:
    try:
        from plotly.subplots import make_subplots
        import plotly.graph_objects as go
    except Exception as exc:
        console.print(f"[red]plotly not available[/red]: {exc}")
        return None

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = Path("outputs") / "diff" / output_prefix
    out_dir.mkdir(parents=True, exist_ok=True)
    html_path = (out_dir / f"{output_prefix}_{timestamp}.html").resolve()

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        subplot_titles=("BTCUSDT diff (%)", "ETHUSDT diff (%)"),
        vertical_spacing=0.08,
    )

    for idx, symbol in enumerate(["BTCUSDT", "ETHUSDT"], start=1):
        records = [r for r in store.compare_records if r.symbol == symbol]
        name = symbol
        if not records:
            records = [r for r in store.all_records if r.symbol == symbol]
            name = f"{symbol} (all)"
        xs = [datetime.fromtimestamp(r.ts) for r in records]
        ys = [r.diff_pct for r in records]
        custom = [
            [r.weex_price, r.binance_mid, r.diff_abs, r.time_delta] for r in records
        ]
        fig.add_trace(
            go.Scatter(
                x=xs,
                y=ys,
                mode="lines",
                name=name,
                customdata=custom,
                hovertemplate=(
                    "time=%{x}<br>"
                    "diff_pct=%{y:.6f}%<br>"
                    "weex=%{customdata[0]:.8f}<br>"
                    "binance_mid=%{customdata[1]:.8f}<br>"
                    "diff_abs=%{customdata[2]:.8f}<br>"
                    "window_s=%{customdata[3]:.3f}<extra></extra>"
                ),
            ),
            row=idx,
            col=1,
        )

    fig.update_layout(title="Weex vs Binance diff (%)")
    fig.update_yaxes(title_text="Diff % (weex - binance)", row=1, col=1)
    fig.update_yaxes(title_text="Diff % (weex - binance)", row=2, col=1)
    fig.update_xaxes(title_text="Time", row=2, col=1)

    fig.write_html(html_path)
    console.print(f"[green]wrote[/green] {html_path}")
    return html_path


@app.command(help="Compare Weex vs Binance USDT pairs (BTC/ETH) and record diff.")
def run(
    window_seconds: float = typer.Option(2.0, "--window-seconds", help="Match window (seconds)."),
    threshold_pct: float = typer.Option(0.5, "--threshold-pct", help="Large diff threshold (%)."),
    output_prefix: str = typer.Option("weex_binance_diff", "--output-prefix", help="Output file prefix."),
    open_html: bool = typer.Option(False, "--open", help="Open HTML report after exit."),
) -> None:
    env = load_env_file(Path(__file__).resolve().parents[2] / ".env")
    weex_ws = os.getenv("WEEX_PUBLIC_WS", env.get("WEEX_PUBLIC_WS", WEEX_PUBLIC_WS_URL))
    binance_ws = os.getenv("BINANCE_PUBLIC_WS", env.get("BINANCE_PUBLIC_WS", BINANCE_PUBLIC_WS_URL))

    store = DiffStore(symbols=BASE_SYMBOLS, window_seconds=window_seconds, threshold_pct=threshold_pct)
    strip_proxy_env(NO_PROXY_HOSTS)

    async def runner() -> None:
        await asyncio.gather(
            weex_loop(weex_ws, WEEX_SYMBOLS, store),
            binance_loop(binance_ws, BASE_SYMBOLS, store),
        )

    try:
        asyncio.run(runner())
    except KeyboardInterrupt:
        console.print("[yellow]stopping, generating report...[/yellow]")
        write_report(store, output_prefix)
        html_path = write_plot(store, output_prefix)
        if open_html and html_path:
            import webbrowser

            webbrowser.open(html_path.as_uri())


if __name__ == "__main__":
    app()
