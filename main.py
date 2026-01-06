#!/usr/bin/env python3
"""weex-calc CLI entrypoint."""
import typer

from src.cli.commands import diff, serve, ticker

app = typer.Typer(name="weex-calc", help="WebSocket tools for Weex/Binance data.")
app.add_typer(diff.app, name="diff", help="Compare exchange diffs.")
app.add_typer(ticker.app, name="ticker", help="Show live ticks.")
app.add_typer(serve.app, name="serve", help="Serve the web viewer.")

if __name__ == "__main__":
    app()