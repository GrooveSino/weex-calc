#!/usr/bin/env python3
import json
import urllib.request

SERVICES = [
    "https://api.ipify.org?format=json",
    "https://ifconfig.me/all.json",
    "https://ipinfo.io/json",
]


def fetch(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "weex-calc/1.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = resp.read().decode("utf-8")
    return json.loads(data)


def main() -> None:
    for url in SERVICES:
        try:
            data = fetch(url)
        except Exception as exc:
            print(f"{url} -> error: {exc}")
            continue
        ip = data.get("ip") or data.get("addr") or data.get("ip_addr") or data.get("ip_address")
        if not ip and "all.json" in url:
            ip = data.get("ip_addr") or data.get("ip_address") or data.get("ip")
        print(f"{url} -> {ip}")


if __name__ == "__main__":
    main()
