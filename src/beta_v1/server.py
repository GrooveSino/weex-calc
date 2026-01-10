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
    conn = sqlite3.connect(db_path, timeout=2.0)
    try:
        conn.execute("PRAGMA busy_timeout=2000;")
        ensure_results_table(conn)
        configs = read_latest_results(conn)
    finally:
        conn.close()
    now = time.time()
    return {"ts": now, "configs": configs}


async def serve_beta(
    db_path: Path, secret_path: Path, host: str, port: int, rate_hz: float
) -> None:
    secret = load_secret(secret_path)
    min_interval = 1.0 / rate_hz if rate_hz > 0 else 0.0
    cache = {"payload": None, "ts": 0.0}
    cache_lock = asyncio.Lock()
    cache_ready = asyncio.Event()

    async def refresh_cache() -> None:
        while True:
            try:
                payload = build_payload(db_path)
            except Exception as exc:
                print(f"[beta-ws] cache refresh error: {exc}")
                await asyncio.sleep(0.2)
                continue
            async with cache_lock:
                cache["payload"] = payload
                cache["ts"] = time.time()
                cache_ready.set()
            await asyncio.sleep(0.2)

    async def handler(ws):
        last_ts = 0.0
        authed = False
        peer = getattr(ws, "remote_address", None)
        peer_text = f"{peer[0]}:{peer[1]}" if peer else "unknown"
        print(f"[beta-ws] connected: {peer_text}")
        async for msg in ws:
            print(f"[beta-ws] request: {peer_text}")
            try:
                payload = json.loads(msg)
            except json.JSONDecodeError:
                try:
                    await ws.send(json.dumps({"error": "invalid_json"}))
                    print(f"[beta-ws] invalid_json: {peer_text}")
                except websockets.exceptions.ConnectionClosed:
                    return
                continue

            if not authed:
                if payload.get("auth") != secret:
                    print(f"[beta-ws] unauthorized: {peer_text}")
                    try:
                        await ws.send(json.dumps({"error": "unauthorized"}))
                    except websockets.exceptions.ConnectionClosed:
                        return
                    await ws.close()
                    return
                authed = True
                print(f"[beta-ws] authed: {peer_text}")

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
                    print(f"[beta-ws] rate_limited: {peer_text}")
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
                except Exception as exc:
                    print(f"[beta-ws] build_payload error for {peer_text}: {exc}")
                    try:
                        await ws.send(json.dumps({"error": "server_error"}))
                    except websockets.exceptions.ConnectionClosed:
                        return
                    continue
            try:
                await ws.send(json.dumps(response, ensure_ascii=False))
                print(f"[beta-ws] sent payload to {peer_text}")
            except websockets.exceptions.ConnectionClosed:
                return
            continue

    async with websockets.serve(handler, host, port):
        await asyncio.gather(refresh_cache(), asyncio.Future())
