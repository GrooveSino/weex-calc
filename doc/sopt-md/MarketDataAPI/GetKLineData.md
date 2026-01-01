# 获取K线数据

HTTP请求 获取K线数据

- GET /api/v2/market/candles
权重(IP): 1

请求参数

请求示例

```bash
curl "https://api-spot.weex.com/api/v2/market/candles?symbol=BTCUSDT_SPBL&period=30m&limit="
```

返回参数

返回示例

```json
{
  "code": "00000",
  "msg": "success",
  "requestTime": 1743669821003,
  "data": [
    [
      1743669000000,
      "83654.0",
      "83778.0",
      "83531.5",
      "83688.7",
      "248.17024800",
      "20755885.859164900"
    ],
    [
      1743667200000,
      "83457.9",
      "83719.0",
      "83457.9",
      "83654.0",
      "247.94000200",
      "20730711.264144200"
    ]
  ]
}
```
