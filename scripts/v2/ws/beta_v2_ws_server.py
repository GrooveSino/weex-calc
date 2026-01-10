#!/usr/bin/env python3
"""Beta v2 WebSocket server entrypoint."""

import asyncio
from pathlib import Path

import click
import typer

from src.beta_v2.config import DEFAULT_CONFIG
from src.beta_v2.services.server import serve_beta_v2
from src.beta_v1.config import DEFAULT_DB_PATH


app = typer.Typer(add_completion=False)


def _run(
    db_path: Path = typer.Option(
        DEFAULT_DB_PATH, "--db-path", "-d", help="SQLite DB path"
    ),
    secret_path: Path = typer.Option(
        Path("keysecret"),
        "--secret-path",
        help="Secret file path (one secret per line)",
    ),
    host: str = typer.Option("0.0.0.0", "--host", help="Host to bind"),
    port: int = typer.Option(9021, "--port", help="Port to listen on"),
    rate_hz: float = typer.Option(
        5.0, "--rate-hz", help="Max request rate per connection"
    ),
) -> None:
    mode = DEFAULT_CONFIG.weight_mode
    print(
        f"beta v2 ws server: ws://{host}:{port} (db={db_path}, rate={rate_hz}Hz, mode={mode})"
    )
    asyncio.run(serve_beta_v2(db_path, secret_path, host, port, rate_hz))


@app.callback(invoke_without_command=True)
def main(
    ctx: click.Context,
    db_path: Path = typer.Option(
        DEFAULT_DB_PATH, "--db-path", "-d", help="SQLite DB path"
    ),
    secret_path: Path = typer.Option(
        Path("keysecret"),
        "--secret-path",
        help="Secret file path (one secret per line)",
    ),
    host: str = typer.Option("0.0.0.0", "--host", help="Host to bind"),
    port: int = typer.Option(9021, "--port", help="Port to listen on"),
    rate_hz: float = typer.Option(
        5.0, "--rate-hz", help="Max request rate per connection"
    ),
) -> None:
    if ctx.invoked_subcommand:
        return
    _run(db_path, secret_path, host, port, rate_hz)


@app.command(name="run", help="Serve beta v2 data over WebSocket.")
def run_command(
    db_path: Path = typer.Option(
        DEFAULT_DB_PATH, "--db-path", "-d", help="SQLite DB path"
    ),
    secret_path: Path = typer.Option(
        Path("keysecret"),
        "--secret-path",
        help="Secret file path (one secret per line)",
    ),
    host: str = typer.Option("0.0.0.0", "--host", help="Host to bind"),
    port: int = typer.Option(9021, "--port", help="Port to listen on"),
    rate_hz: float = typer.Option(
        5.0, "--rate-hz", help="Max request rate per connection"
    ),
) -> None:
    _run(db_path, secret_path, host, port, rate_hz)


if __name__ == "__main__":
    app()
