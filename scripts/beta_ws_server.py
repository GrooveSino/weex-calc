#!/usr/bin/env python3
"""Beta monitor WebSocket server entrypoint."""
import asyncio
from pathlib import Path
import sys

import typer
import click

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.beta_monitor.config import DEFAULT_DB_PATH
from src.beta_monitor.server import serve_beta

app = typer.Typer(add_completion=False)


def _run(
    db_path: Path = typer.Option(DEFAULT_DB_PATH, "--db-path", "-d", help="SQLite DB path"),
    secret_path: Path = typer.Option(Path("keysecret"), "--secret-path", help="Secret file path"),
    host: str = typer.Option("0.0.0.0", "--host", help="Host to bind"),
    port: int = typer.Option(9011, "--port", help="Port to listen on"),
    rate_hz: float = typer.Option(5.0, "--rate-hz", help="Max request rate per connection"),
) -> None:
    print(f"beta ws server: ws://{host}:{port} (db={db_path}, rate={rate_hz}Hz)")
    asyncio.run(serve_beta(db_path, secret_path, host, port, rate_hz))


@app.callback(invoke_without_command=True)
def main(
    ctx: click.Context,
    db_path: Path = typer.Option(DEFAULT_DB_PATH, "--db-path", "-d", help="SQLite DB path"),
    secret_path: Path = typer.Option(Path("keysecret"), "--secret-path", help="Secret file path"),
    host: str = typer.Option("0.0.0.0", "--host", help="Host to bind"),
    port: int = typer.Option(9011, "--port", help="Port to listen on"),
    rate_hz: float = typer.Option(5.0, "--rate-hz", help="Max request rate per connection"),
) -> None:
    if ctx.invoked_subcommand:
        return
    _run(db_path, secret_path, host, port, rate_hz)


@app.command(name="run", help="Serve beta data over WebSocket.")
def run_command(
    db_path: Path = typer.Option(DEFAULT_DB_PATH, "--db-path", "-d", help="SQLite DB path"),
    secret_path: Path = typer.Option(Path("keysecret"), "--secret-path", help="Secret file path"),
    host: str = typer.Option("0.0.0.0", "--host", help="Host to bind"),
    port: int = typer.Option(9011, "--port", help="Port to listen on"),
    rate_hz: float = typer.Option(5.0, "--rate-hz", help="Max request rate per connection"),
) -> None:
    _run(db_path, secret_path, host, port, rate_hz)


if __name__ == "__main__":
    app()
