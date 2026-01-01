# 获取全部Ticker信息

HTTP请求 获取全部ticker信息

- GET /api/v2/market/tickers
权重(IP): 20

请求参数

NONE

请求示例

```bash
curl "https://api-spot.weex.com/api/v2/market/tickers"
```

返回参数

返回示例

```json
{
  "code": "00000",
  "msg": "success",
  "requestTime": 1743667090710,
  "data": [
    {
      "symbol": "BTCUSDT_SPBL",
      "priceChange": "-628.0",
      "priceChangePercent": "-0.007465",
      "trades": 106283,
      "size": "78680.72453000",
      "value": "6740487302.7932238000",
      "high": "88495.5",
      "low": "82175.9",
      "open": "84125.9",
      "close": "83497.9",
      "highTime": 1743625002550,
      "lowTime": 1743638655112,
      "startTime": 1743577200000,
      "endTime": 1743666300000,
      "lastPrice": "83497.9",
      "openInterest": "0",
      "ts": 1750060557824
    }
  ]
}
```
