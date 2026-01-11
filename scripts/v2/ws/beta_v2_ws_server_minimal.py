#!/usr/bin/env python3
"""Beta v2 minimal WebSocket server entrypoint."""

import asyncio
from pathlib import Path
import sys

import typer
import click


app = typer.Typer(add_completion=False)


def _run(
    db_path: Path = typer.Option(
        Path("data/beta_v2.db"), "--db-path", "-d", help="Beta v2 SQLite DB path"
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
    root = Path(__file__).resolve()
    while root != root.parent and not (root / "src").exists():
        root = root.parent
    src_root = root / "src"
    if str(src_root) not in sys.path:
        sys.path.insert(0, str(src_root))
    from beta_v2.services.server_minimal import serve_beta_v2_minimal
    print(f"beta v2 ws minimal: ws://{host}:{port} (db={db_path}, rate={rate_hz}Hz)")
    asyncio.run(serve_beta_v2_minimal(db_path, secret_path, host, port, rate_hz))


@app.callback(invoke_without_command=True)
def main(
    ctx: click.Context,
    db_path: Path = typer.Option(
        Path("data/beta_v2.db"), "--db-path", "-d", help="Beta v2 SQLite DB path"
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
