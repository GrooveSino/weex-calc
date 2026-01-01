#!/usr/bin/env python3
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

BASE_URL = "https://api-spot.weex.com"
DEPTH_ENDPOINT = "/api/v2/market/depth"


def load_env(path: Path) -> dict:
    env = {}
    if not path.exists():
        return env
    lines = path.read_text(encoding="utf-8").splitlines()
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, val = line.split("=", 1)
            env[key.strip()] = val.strip()
        else:
            env.setdefault("__raw__", []).append(line)
    return env


def normalize_symbol(raw: str) -> str:
    raw = raw.strip().replace("/", "").replace("_", "").upper()
    if raw in ("USDT2BTC", "USDTBTC", "BTCUSDT"):
        return "BTCUSDT_SPBL"
    if raw.endswith("SPBL"):
        return raw
    return raw


def fetch_depth(symbol: str, depth_type: str, limit: str) -> dict:
    params = {
        "symbol": symbol,
        "type": depth_type,
        "limit": limit,
    }
    url = BASE_URL + DEPTH_ENDPOINT + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "weex-calc/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = resp.read().decode("utf-8")
    return json.loads(data)


def main() -> int:
    symbol = "USDT2BTC"
    depth_type = "step0"
    limit = "50"

    if len(sys.argv) > 1:
        symbol = sys.argv[1]
    if len(sys.argv) > 2:
        depth_type = sys.argv[2]
    if len(sys.argv) > 3:
        limit = sys.argv[3]

    env = load_env(Path(__file__).parent / ".env")
    if "API_KEY" in os.environ:
        env["API_KEY"] = os.environ["API_KEY"]
    if "API_SECRET" in os.environ:
        env["API_SECRET"] = os.environ["API_SECRET"]
    if "__raw__" in env and "API_KEY" not in env and "API_SECRET" not in env:
        raw = env["__raw__"]
        if len(raw) >= 2:
            env["API_KEY"] = raw[0]
            env["API_SECRET"] = raw[1]

    norm_symbol = normalize_symbol(symbol)

    # Public market data doesn't require authentication; env is loaded for future use.
    _ = env.get("API_KEY")

    data = fetch_depth(norm_symbol, depth_type, limit)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
