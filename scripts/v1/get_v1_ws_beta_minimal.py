"""Minimal WS client (requires: pip install websockets)."""

import asyncio
import json
import websockets

URI = "ws://103.231.13.190:9011"
AUTH = "REDACTED_CREDENTIAL"


async def main():
    async with websockets.connect(URI) as ws:
        for _ in range(5):
            await ws.send(json.dumps({"auth": AUTH}))
            print(await ws.recv())


asyncio.run(main())
