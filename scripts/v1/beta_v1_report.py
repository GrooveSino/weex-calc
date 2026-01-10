#!/usr/bin/env python3
"""Generate a historical beta/correlation report using Plotly."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import sqlite3

import typer

from rich.progress import Progress, BarColumn, TimeRemainingColumn, TextColumn
from plotly.subplots import make_subplots
import plotly.graph_objects as go

from src.beta_v1.calculator import BetaCalculator
from src.beta_v1.config import (
    CONSERVATIVE_CONFIG,
    BALANCED_CONFIG,
    AGGRESSIVE_CONFIG,
    CORRELATION_THRESHOLD,
    BETA_STABILITY_THRESHOLD,
    DEFAULT_DB_PATH,
    RESAMPLE_INTERVAL,
    MAX_FILL_GAP,
    TIMEZONE_CST,
)

app = typer.Typer(add_completion=False)


def get_db_range(db_path: Path) -> tuple[float, float] | None:
    if not db_path.exists():
        return None
    conn = sqlite3.connect(db_path)
    try:
        row = conn.execute(
            """
            SELECT MIN(timestamp), MAX(timestamp)
            FROM ticks
            WHERE symbol IN ('BTCUSDT', 'ETHUSDT')
            """
        ).fetchone()
        if not row or row[0] is None or row[1] is None:
            return None
        return float(row[0]), float(row[1])
    finally:
        conn.close()


def build_timepoints(start_ts: float, end_ts: float, step_minutes: int) -> list[float]:
    step = step_minutes * 60
    points = []
    ts = start_ts
    while ts <= end_ts:
        points.append(ts)
        ts += step
    return points


def format_ts(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=TIMEZONE_CST).strftime("%Y-%m-%d %H:%M:%S")


@app.command(help="Generate beta/correlation report (Plotly HTML).")
def run(
    db_path: Path = typer.Option(
        DEFAULT_DB_PATH, "--db-path", "-d", help="SQLite DB path"
    ),
    output: Path = typer.Option(
        Path("outputs/beta_report.html"), "--output", "-o", help="Output HTML file"
    ),
    step_minutes: int = typer.Option(
        5, "--step-minutes", help="Sampling step in minutes"
    ),
    start: str | None = typer.Option(
        None, "--start", help="Start time (YYYY-mm-dd HH:MM:SS, CST)"
    ),
    end: str | None = typer.Option(
        None, "--end", help="End time (YYYY-mm-dd HH:MM:SS, CST)"
    ),
) -> None:
    db_range = get_db_range(db_path)
    if not db_range:
        raise typer.BadParameter("no data found in ticks table")

    db_start, db_end = db_range
    if start:
        start_ts = (
            datetime.strptime(start, "%Y-%m-%d %H:%M:%S")
            .replace(tzinfo=TIMEZONE_CST)
            .timestamp()
        )
    else:
        start_ts = db_start
    if end:
        end_ts = (
            datetime.strptime(end, "%Y-%m-%d %H:%M:%S")
            .replace(tzinfo=TIMEZONE_CST)
            .timestamp()
        )
    else:
        end_ts = db_end

    if start_ts >= end_ts:
        raise typer.BadParameter("start must be earlier than end")
    if step_minutes <= 0:
        raise typer.BadParameter("step-minutes must be > 0")

    timepoints = build_timepoints(start_ts, end_ts, step_minutes)
    if not timepoints:
        raise typer.BadParameter("no timepoints generated")

    calculator = BetaCalculator(db_path)
    configs = [CONSERVATIVE_CONFIG, BALANCED_CONFIG, AGGRESSIVE_CONFIG]

    series = {cfg.name: {"beta": [], "corr": [], "points": []} for cfg in configs}
    xs = [datetime.fromtimestamp(ts, tz=TIMEZONE_CST) for ts in timepoints]

    total_steps = len(timepoints) * len(configs)
    progress = Progress(
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("{task.completed}/{task.total}"),
        TimeRemainingColumn(),
    )
    with progress:
        task = progress.add_task("Calculating beta", total=total_steps)
        for ts in timepoints:
            for cfg in configs:
                result = calculator.calculate_beta(cfg.window_hours, end_ts=ts)
                beta = result.get("beta") if result else None
                corr = result.get("correlation") if result else None
                points = result.get("data_points") if result else 0
                series[cfg.name]["beta"].append(beta)
                series[cfg.name]["corr"].append(corr)
                series[cfg.name]["points"].append(points)
                progress.advance(task, 1)

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        subplot_titles=("Beta", "Correlation"),
        vertical_spacing=0.08,
    )
    config_text = (
        f"Configs: {CONSERVATIVE_CONFIG.emoji}{CONSERVATIVE_CONFIG.name} "
        f"{CONSERVATIVE_CONFIG.window_hours}h/{CONSERVATIVE_CONFIG.refresh_interval}s, "
        f"{BALANCED_CONFIG.emoji}{BALANCED_CONFIG.name} "
        f"{BALANCED_CONFIG.window_hours}h/{BALANCED_CONFIG.refresh_interval}s, "
        f"{AGGRESSIVE_CONFIG.emoji}{AGGRESSIVE_CONFIG.name} "
        f"{AGGRESSIVE_CONFIG.window_hours}h/{AGGRESSIVE_CONFIG.refresh_interval}s. "
        f"Params: resample={RESAMPLE_INTERVAL}s, max_fill_gap={MAX_FILL_GAP}s, "
        f"corr_threshold={CORRELATION_THRESHOLD}, beta_stability={BETA_STABILITY_THRESHOLD}."
    )

    color_map = {
        "保守": "#d95f0e",
        "平衡": "#2b7a78",
        "激进": "#6b5f54",
    }

    for cfg in configs:
        name = cfg.name
        color = color_map.get(name, None)
        fig.add_trace(
            go.Scatter(
                x=xs,
                y=series[name]["beta"],
                mode="lines",
                name=f"{cfg.emoji} {name} beta",
                line={"color": color} if color else None,
                customdata=series[name]["points"],
                hovertemplate="time=%{x}<br>beta=%{y:.4f}<br>points=%{customdata}<extra></extra>",
            ),
            row=1,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=xs,
                y=series[name]["corr"],
                mode="lines",
                name=f"{cfg.emoji} {name} corr",
                line={"color": color, "dash": "dot"} if color else {"dash": "dot"},
                customdata=series[name]["points"],
                hovertemplate="time=%{x}<br>corr=%{y:.4f}<br>points=%{customdata}<extra></extra>",
            ),
            row=2,
            col=1,
        )

    fig.update_layout(
        title=f"Beta/Correlation Report ({format_ts(start_ts)} -> {format_ts(end_ts)})",
        height=720,
        legend={"orientation": "h"},
        annotations=[
            {
                "text": config_text,
                "xref": "paper",
                "yref": "paper",
                "x": 0,
                "y": -0.18,
                "showarrow": False,
                "align": "left",
                "font": {"size": 12, "color": "#333"},
            }
        ],
        shapes=[
            {
                "type": "rect",
                "xref": "paper",
                "yref": "y2",
                "x0": 0,
                "x1": 1,
                "y0": CORRELATION_THRESHOLD,
                "y1": 1,
                "fillcolor": "rgba(46, 125, 50, 0.12)",
                "line": {"width": 0},
                "layer": "below",
            },
            {
                "type": "rect",
                "xref": "paper",
                "yref": "y2",
                "x0": 0,
                "x1": 1,
                "y0": -1,
                "y1": CORRELATION_THRESHOLD,
                "fillcolor": "rgba(198, 40, 40, 0.10)",
                "line": {"width": 0},
                "layer": "below",
            },
            {
                "type": "line",
                "xref": "paper",
                "yref": "y2",
                "x0": 0,
                "x1": 1,
                "y0": CORRELATION_THRESHOLD,
                "y1": CORRELATION_THRESHOLD,
                "line": {"color": "rgba(198, 40, 40, 0.8)", "width": 1, "dash": "dash"},
            },
        ],
    )
    fig.update_yaxes(title_text="Beta", row=1, col=1)
    fig.update_yaxes(title_text="Correlation", row=2, col=1)
    fig.update_xaxes(title_text="Time", row=2, col=1)

    output.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(output)
    typer.echo(f"wrote {output}")


if __name__ == "__main__":
    app()
