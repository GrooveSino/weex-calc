"""Minimal WS client (requires: pip install websockets)."""

import asyncio
import json
import os
import websockets

URI = "ws://103.231.13.190:9011"


async def main():
    token = os.environ.get("BETA_WS_AUTH_TOKEN", "").strip()
    if not token:
        raise SystemExit("Set BETA_WS_AUTH_TOKEN before running this client.")
    async with websockets.connect(URI) as ws:
        for _ in range(5):
            await ws.send(json.dumps({"auth": token}))
            print(await ws.recv())


asyncio.run(main())
