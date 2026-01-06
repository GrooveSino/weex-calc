"""WebSocket helpers."""
import os
import ssl
import time
from contextlib import asynccontextmanager

import certifi
import websockets


def create_ssl_context() -> ssl.SSLContext:
    return ssl.create_default_context(cafile=certifi.where())


def strip_proxy_env(hosts: str) -> None:
    keys = [
        "ALL_PROXY",
        "all_proxy",
        "HTTP_PROXY",
        "http_proxy",
        "HTTPS_PROXY",
        "https_proxy",
    ]
    for key in keys:
        os.environ.pop(key, None)
    no_proxy = os.environ.get("NO_PROXY", "")
    if hosts not in no_proxy:
        os.environ["NO_PROXY"] = ",".join([p for p in [no_proxy, hosts] if p])


def interval_from_hz(print_hz: float) -> float:
    return 0.0 if print_hz <= 0 else 1.0 / print_hz


def should_print(last_ts: float, interval: float) -> bool:
    if interval <= 0:
        return True
    return (time.time() - last_ts) >= interval


@asynccontextmanager
async def ws_connect(
    ws_url: str,
    ssl_context: ssl.SSLContext,
    *,
    extra_headers: dict | None = None,
    ping_interval: float | None = None,
):
    connect_kwargs = {"ping_interval": ping_interval, "ssl": ssl_context}
    if extra_headers:
        connect_kwargs["extra_headers"] = extra_headers
    try:
        async with websockets.connect(ws_url, **connect_kwargs) as ws:
            yield ws
    except TypeError as exc:
        if "extra_headers" not in str(exc) or not extra_headers:
            raise
        connect_kwargs.pop("extra_headers", None)
        async with websockets.connect(ws_url, **connect_kwargs) as ws:
            yield ws
