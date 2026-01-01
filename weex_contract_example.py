#!/usr/bin/env python3
import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import time
import requests

BASE_URL = "https://api-contract.weex.com"


def normalize_query_string(query_string: str) -> str:
    return query_string.lstrip("?") if query_string else ""
	

def generate_signature(secret_key, timestamp, method, request_path, query_string, body):
    qs = normalize_query_string(query_string)
    qs_part = "?" + qs if qs else ""
    message = timestamp + method.upper() + request_path + qs_part + str(body)
    signature = hmac.new(secret_key.encode(), message.encode(), hashlib.sha256).digest()
    return base64.b64encode(signature).decode()


def generate_signature_get(secret_key, timestamp, method, request_path, query_string):
    qs = normalize_query_string(query_string)
    qs_part = "?" + qs if qs else ""
    message = timestamp + method.upper() + request_path + qs_part
    signature = hmac.new(secret_key.encode(), message.encode(), hashlib.sha256).digest()
    return base64.b64encode(signature).decode()


def send_request_post(api_key, secret_key, access_passphrase, method, request_path, query_string, body):
    timestamp = str(int(time.time() * 1000))
    body = json.dumps(body)
    signature = generate_signature(secret_key, timestamp, method, request_path, query_string, body)

    headers = {
        "ACCESS-KEY": api_key,
        "ACCESS-SIGN": signature,
        "ACCESS-TIMESTAMP": timestamp,
        "ACCESS-PASSPHRASE": access_passphrase,
        "Content-Type": "application/json",
        "locale": "zh-CN",
    }

    url = BASE_URL
    if method == "GET":
        response = requests.get(url + request_path, headers=headers, timeout=20)
    elif method == "POST":
        response = requests.post(url + request_path, headers=headers, data=body, timeout=20)
    else:
        raise ValueError(f"Unsupported method: {method}")
    return response


def send_request_get(api_key, secret_key, access_passphrase, method, request_path, query_string):
    timestamp = str(int(time.time() * 1000))
    signature = generate_signature_get(secret_key, timestamp, method, request_path, query_string)

    headers = {
        "ACCESS-KEY": api_key,
        "ACCESS-SIGN": signature,
        "ACCESS-TIMESTAMP": timestamp,
        "ACCESS-PASSPHRASE": access_passphrase,
        "Content-Type": "application/json",
        "locale": "zh-CN",
    }

    url = BASE_URL
    qs = normalize_query_string(query_string)
    qs_part = "?" + qs if qs else ""
    if method == "GET":
        response = requests.get(url + request_path + qs_part, headers=headers, timeout=20)
    else:
        raise ValueError(f"Unsupported method: {method}")
    return response


def get(api_key, secret_key, access_passphrase):
    request_path = "/capi/v2/account/position/singlePosition"
    query_string = "symbol=cmt_btcusdt"
    response = send_request_get(api_key, secret_key, access_passphrase, "GET", request_path, query_string)
    print(response.status_code)
    print(response.text)


def post(api_key, secret_key, access_passphrase):
    request_path = "/capi/v2/order/placeOrder"
    body = {
        "symbol": "cmt_ethusdt",
        "client_oid": "71557515757447",
        "size": "0.01",
        "type": "1",
        "order_type": "0",
        "match_price": "1",
        "price": "80000",
    }
    query_string = ""
    response = send_request_post(api_key, secret_key, access_passphrase, "POST", request_path, query_string, body)
    print(response.status_code)
    print(response.text)


def load_env_file(path: Path) -> dict:
    env = {}
    if not path.exists():
        return env
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, val = line.split("=", 1)
            env[key.strip()] = val.strip()
        else:
            env.setdefault("__raw__", []).append(line)
    return env


def main():
    api_key = os.getenv("WEEX_API_KEY", "")
    secret_key = os.getenv("WEEX_SECRET_KEY", "")
    access_passphrase = os.getenv("WEEX_PASSPHRASE", "")

    if not api_key or not secret_key or not access_passphrase:
        env = load_env_file(Path(__file__).parent / ".env")
        api_key = api_key or env.get("WEEX_API_KEY", "") or env.get("API_KEY", "")
        secret_key = secret_key or env.get("WEEX_SECRET_KEY", "") or env.get("API_SECRET", "") or env.get("SECRET_KEY", "")
        access_passphrase = access_passphrase or env.get("WEEX_PASSPHRASE", "") or env.get("PASSPHRASE", "")
        if (not api_key or not secret_key or not access_passphrase) and "__raw__" in env:
            raw = env["__raw__"]
            if len(raw) >= 3:
                api_key = api_key or raw[0]
                secret_key = secret_key or raw[1]
                access_passphrase = access_passphrase or raw[2]

    if not api_key or not secret_key or not access_passphrase:
        raise SystemExit("Missing WEEX_API_KEY / WEEX_SECRET_KEY / WEEX_PASSPHRASE in env")

    get(api_key, secret_key, access_passphrase)
    post(api_key, secret_key, access_passphrase)


if __name__ == "__main__":
    main()
