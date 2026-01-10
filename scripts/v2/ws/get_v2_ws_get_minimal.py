#!/usr/bin/env python3
"""Minimal beta v2 WS client. Requires `pip install websockets`."""

import asyncio
import json
from pathlib import Path

import websockets


SERVER = "ws://127.0.0.1:9021"
SECRET_PATH = Path("keysecret")


def load_secret(path: Path) -> str:
    lines = [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not lines:
        raise RuntimeError("keysecret is empty")
    return lines[0]


async def main() -> None:
    secret = load_secret(SECRET_PATH)
    async with websockets.connect(SERVER) as ws:
        await ws.send(json.dumps({"auth": secret}))
        resp = await ws.recv()
        print(resp)


if __name__ == "__main__":
    asyncio.run(main())
