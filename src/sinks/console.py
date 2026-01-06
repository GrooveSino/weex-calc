"""Console sink for diff snapshots."""
import time
from dataclasses import dataclass

from rich.console import Console
from rich.table import Table

from src.core.types import PriceDiff
from src.utils.ws import should_print


@dataclass
class Snapshot:
    weex_price: float
    binance_price: float
    diff_abs: float
    diff_pct: float
    time_delta: float
    ts: float


class ConsoleSink:
    def __init__(self, symbols: list[str], threshold_pct: float = 0.0, print_hz: float = 0.5) -> None:
        self.symbols = symbols
        self.threshold_pct = threshold_pct
        self.print_interval = 0.0 if print_hz <= 0 else 1.0 / print_hz
        self._last_print = 0.0
        self._latest: dict[str, Snapshot] = {}
        self._console = Console()

    def write(self, diff: PriceDiff, origin: str | None = None) -> None:
        self._latest[diff.symbol] = Snapshot(
            weex_price=diff.price_a,
            binance_price=diff.price_b,
            diff_abs=diff.diff_abs,
            diff_pct=diff.diff_pct,
            time_delta=diff.time_delta,
            ts=diff.ts,
        )
        if abs(diff.diff_pct) < self.threshold_pct:
            return
        if not should_print(self._last_print, self.print_interval):
            return
        self._last_print = time.time()
        self._print_table()

    def _print_table(self) -> None:
        table = Table(title="WEEX vs BINANCE (latest snapshot)", show_header=True, header_style="bold cyan")
        table.add_column("Symbol", style="bold white")
        table.add_column("Weex Mid", justify="right")
        table.add_column("Binance Mid", justify="right")
        table.add_column("Diff Abs", justify="right")
        table.add_column("Diff %", justify="right")
        table.add_column("Delta(s)", justify="right")

        for symbol in self.symbols:
            snap = self._latest.get(symbol)
            if not snap:
                table.add_row(symbol, "", "", "", "", "")
                continue
            table.add_row(
                symbol,
                f"{snap.weex_price:.8f}",
                f"{snap.binance_price:.8f}",
                f"{snap.diff_abs:.8f}",
                f"{snap.diff_pct:.6f}",
                f"{snap.time_delta:.3f}",
            )

        self._console.print(table)
