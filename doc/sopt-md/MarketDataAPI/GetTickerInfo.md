# 获取某个Ticker信息

HTTP请求 获取某个ticker信息

- GET /api/v2/market/ticker
权重(IP): 1

请求参数

请求示例

```bash
curl "https://api-spot.weex.com/api/v2/market/ticker?symbol=BTCUSDT_SPBL"
```

返回参数

返回示例

```json
{
  "code": "00000",
  "msg": "success",
  "requestTime": 1743665793483,
  "data": {
    "symbol": "BTCUSDT_SPBL",
    "priceChange": "-965.6",
    "priceChangePercent": "-0.011451",
    "trades": 105901,
    "size": "78570.57284800",
    "value": "6731333236.9492884000",
    "high": "88495.5",
    "low": "82175.9",
    "open": "84319.6",
    "close": "83354.0",
    "highTime": 1743625002550,
    "lowTime": 1743638655112,
    "startTime": 1743576300000,
    "endTime": 1743665400000,
    "lastPrice": "83354.0",
    "openInterest": "0",
    "ts": 1750060557824
  }
}
```
