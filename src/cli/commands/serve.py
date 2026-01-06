"""Serve the web viewer backed by SQLite."""
from pathlib import Path

import typer

from src.sinks.web import WebServer, find_latest_db

app = typer.Typer(add_completion=False)


@app.command(help="Serve the SQLite-backed diff viewer.")
def run(
    output_prefix: str = typer.Option("weex_binance_diff", "--output-prefix", help="Output file prefix."),
    db_path: Path | None = typer.Option(
        None,
        "--db-path",
        help="SQLite DB path (default: latest outputs/diff/<prefix>/*/<prefix>.sqlite).",
    ),
    web_path: Path = typer.Option(
        Path("web/weex_binance_diff.html"),
        "--web-path",
        help="HTML file to serve.",
    ),
    host: str = typer.Option("127.0.0.1", "--host", help="Host to bind."),
    port: int = typer.Option(8008, "--port", help="Port to listen on."),
) -> None:
    if db_path is None:
        db_path = find_latest_db(output_prefix)
        if db_path is None:
            raise typer.BadParameter(f"no sqlite found under outputs/diff/{output_prefix}")
    if not db_path.exists():
        raise typer.BadParameter(f"db not found: {db_path}")
    if not web_path.exists():
        raise typer.BadParameter(f"web file not found: {web_path}")

    server = WebServer(db_path=db_path, web_path=web_path, host=host, port=port)
    typer.echo(f"serving {web_path} on http://{host}:{port} (db: {db_path})")
    try:
        server.serve()
    except KeyboardInterrupt:
        typer.echo("server stopped")
