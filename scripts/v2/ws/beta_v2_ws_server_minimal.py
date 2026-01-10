#!/usr/bin/env python3
"""Beta v2 minimal WebSocket server entrypoint."""

import asyncio
from pathlib import Path

from src.beta_v1.config import DEFAULT_DB_PATH
from src.beta_v2.services.server_minimal import serve_beta_v2_minimal

import typer
import click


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
    port: int = typer.Option(9022, "--port", help="Port to listen on"),
    rate_hz: float = typer.Option(
        5.0, "--rate-hz", help="Max request rate per connection"
    ),
) -> None:
    print(f"beta v2 ws minimal: ws://{host}:{port} (db={db_path}, rate={rate_hz}Hz)")
    asyncio.run(serve_beta_v2_minimal(db_path, secret_path, host, port, rate_hz))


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
    port: int = typer.Option(9022, "--port", help="Port to listen on"),
    rate_hz: float = typer.Option(
        5.0, "--rate-hz", help="Max request rate per connection"
    ),
) -> None:
    if ctx.invoked_subcommand:
        return
    _run(db_path, secret_path, host, port, rate_hz)


if __name__ == "__main__":
    app()
