#!/usr/bin/env python3
"""Minimal WebSocket server for beta v2 data."""

import asyncio
import json
import sqlite3
import time
from pathlib import Path

import websockets

from src.beta_v2.services.server import load_secrets
from src.beta_v2.data.storage import ensure_beta_v2_table, read_latest_minimal


def build_payload(db_path: Path) -> dict:
    conn = sqlite3.connect(db_path, timeout=2.0)
    try:
        conn.execute("PRAGMA busy_timeout=2000;")
        ensure_beta_v2_table(conn)
        summary = read_latest_minimal(conn)
    finally:
        conn.close()
    return {"ts": time.time(), "summary": summary}


async def serve_beta_v2_minimal(
    db_path: Path, secret_path: Path, host: str, port: int, rate_hz: float
) -> None:
    secrets = load_secrets(secret_path)
    min_interval = 1.0 / rate_hz if rate_hz > 0 else 0.0
    cache = {"payload": None}
    cache_lock = asyncio.Lock()
    cache_ready = asyncio.Event()

    async def refresh_cache() -> None:
        while True:
            try:
                payload = build_payload(db_path)
            except Exception as exc:
                print(f"[beta-v2-ws-min] cache refresh error: {exc}")
                await asyncio.sleep(0.2)
                continue
            async with cache_lock:
                cache["payload"] = payload
                cache_ready.set()
            await asyncio.sleep(0.2)

    async def handler(ws):
        last_ts = 0.0
        authed = False
        peer = getattr(ws, "remote_address", None)
        peer_text = f"{peer[0]}:{peer[1]}" if peer else "unknown"
        print(f"[beta-v2-ws-min] connected: {peer_text}")
        async for msg in ws:
            try:
                payload = json.loads(msg)
            except json.JSONDecodeError:
                try:
                    await ws.send(json.dumps({"error": "invalid_json"}))
                except websockets.exceptions.ConnectionClosed:
                    return
                continue

            if not authed:
                if payload.get("auth") not in secrets:
                    try:
                        await ws.send(json.dumps({"error": "unauthorized"}))
                    except websockets.exceptions.ConnectionClosed:
                        return
                    await ws.close()
                    return
                authed = True
                print(f"[beta-v2-ws-min] authed: {peer_text}")

            now = time.time()
            if min_interval and (now - last_ts) < min_interval:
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
            if not cache_ready.is_set():
                try:
                    await asyncio.wait_for(cache_ready.wait(), timeout=2.0)
                except asyncio.TimeoutError:
                    pass
            async with cache_lock:
                response = cache["payload"]
            if response is None:
                try:
                    response = build_payload(db_path)
                except Exception:
                    try:
                        await ws.send(json.dumps({"error": "server_error"}))
                    except websockets.exceptions.ConnectionClosed:
                        return
                    continue
            try:
                await ws.send(json.dumps(response, ensure_ascii=False))
                print(f"[beta-v2-ws-min] sent payload to {peer_text}")
            except websockets.exceptions.ConnectionClosed:
                return

    async with websockets.serve(handler, host, port):
        await asyncio.gather(refresh_cache(), asyncio.Future())
