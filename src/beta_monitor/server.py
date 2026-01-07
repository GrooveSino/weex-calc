#!/usr/bin/env python3
"""WebSocket server for beta data."""
import asyncio
import json
import sqlite3
import time
from pathlib import Path

import websockets

from .storage import ensure_results_table, read_latest_results


class AuthError(Exception):
    pass


def load_secret(secret_path: Path) -> str:
    if not secret_path.exists():
        raise AuthError(f"secret file not found: {secret_path}")
    secret = secret_path.read_text(encoding="utf-8").strip()
    if len(secret) < 32:
        raise AuthError("secret must be at least 32 characters")
    return secret


def build_payload(db_path: Path) -> dict:
    conn = sqlite3.connect(db_path)
    try:
        ensure_results_table(conn)
        configs = read_latest_results(conn)
    finally:
        conn.close()
    now = time.time()
    return {"ts": now, "configs": configs}


async def serve_beta(db_path: Path, secret_path: Path, host: str, port: int, rate_hz: float) -> None:
    secret = load_secret(secret_path)
    min_interval = 1.0 / rate_hz if rate_hz > 0 else 0.0

    async def handler(ws):
        last_ts = 0.0
        authed = False
        async for msg in ws:
            try:
                payload = json.loads(msg)
            except json.JSONDecodeError:
                if ws.closed:
                    return
                try:
                    await ws.send(json.dumps({"error": "invalid_json"}))
                except websockets.exceptions.ConnectionClosed:
                    return
                continue

            if not authed:
                if payload.get("auth") != secret:
                    if not ws.closed:
                        try:
                            await ws.send(json.dumps({"error": "unauthorized"}))
                        except websockets.exceptions.ConnectionClosed:
                            return
                    await ws.close()
                    return
                authed = True

            now = time.time()
            if min_interval and (now - last_ts) < min_interval:
                if ws.closed:
                    return
                try:
                    await ws.send(
                        json.dumps(
                            {
                                "error": "rate_limited",
                                "retry_after": round(min_interval - (now - last_ts), 3),
                            }
                        )
                    )
                except websockets.exceptions.ConnectionClosed:
                    return
                continue

            last_ts = now
            response = build_payload(db_path)
            if ws.closed:
                return
            try:
                await ws.send(json.dumps(response, ensure_ascii=False))
            except websockets.exceptions.ConnectionClosed:
                return

    async with websockets.serve(handler, host, port):
        await asyncio.Future()
