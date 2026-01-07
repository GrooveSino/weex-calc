#!/usr/bin/env python3
"""WebSocket server for beta data."""
import asyncio
import json
import time
from pathlib import Path

import websockets

from .calculator import BetaCalculator
from .config import ALL_CONFIGS, TIMEZONE_CST
from datetime import datetime


class AuthError(Exception):
    pass


def load_secret(secret_path: Path) -> str:
    if not secret_path.exists():
        raise AuthError(f"secret file not found: {secret_path}")
    secret = secret_path.read_text(encoding="utf-8").strip()
    if len(secret) < 32:
        raise AuthError("secret must be at least 32 characters")
    return secret


def build_payload(calculators: dict, end_ts: float) -> dict:
    configs = []
    for cfg in ALL_CONFIGS:
        result = calculators[cfg.name].calculate_beta(cfg.window_hours, end_ts=end_ts)
        updated_iso = datetime.fromtimestamp(end_ts, tz=TIMEZONE_CST).isoformat(timespec="seconds")
        configs.append(
            {
                "name": cfg.name,
                "emoji": cfg.emoji,
                "window_hours": cfg.window_hours,
                "refresh_interval": cfg.refresh_interval,
                "beta": result.get("beta"),
                "correlation": result.get("correlation"),
                "beta_ok": result.get("beta_ok"),
                "beta_stable": result.get("beta_stable"),
                "data_points": result.get("data_points"),
                "error": result.get("error"),
                "updated_at": end_ts,
                "updated_at_iso": updated_iso,
            }
        )
    return {"ts": end_ts, "configs": configs}


async def serve_beta(db_path: Path, secret_path: Path, host: str, port: int, rate_hz: float) -> None:
    secret = load_secret(secret_path)
    min_interval = 1.0 / rate_hz if rate_hz > 0 else 0.0
    calculators = {cfg.name: BetaCalculator(db_path) for cfg in ALL_CONFIGS}

    async def handler(ws):
        last_ts = 0.0
        authed = False
        async for msg in ws:
            try:
                payload = json.loads(msg)
            except json.JSONDecodeError:
                await ws.send(json.dumps({"error": "invalid_json"}))
                continue

            if not authed:
                if payload.get("auth") != secret:
                    await ws.send(json.dumps({"error": "unauthorized"}))
                    await ws.close()
                    return
                authed = True

            now = time.time()
            if min_interval and (now - last_ts) < min_interval:
                await ws.send(
                    json.dumps(
                        {
                            "error": "rate_limited",
                            "retry_after": round(min_interval - (now - last_ts), 3),
                        }
                    )
                )
                continue

            last_ts = now
            response = build_payload(calculators, end_ts=now)
            await ws.send(json.dumps(response, ensure_ascii=False))

    async with websockets.serve(handler, host, port):
        await asyncio.Future()
