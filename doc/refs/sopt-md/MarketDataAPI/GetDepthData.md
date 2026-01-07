# 获取深度数据

HTTP请求 获取深度数据

- GET /api/v2/market/depth
权重(IP): 1

请求参数

请求示例

```bash
curl "https://api-spot.weex.com/api/v2/market/depth?symbol=BTCUSDT_SPBL&type=step0&limit="
```

返回参数

返回示例

```json
{
  "code": "00000",
  "msg": "success",
  "requestTime": 1622102974025,
  "data": {
    "asks": [
      [
        "38084.5",
        "0.0039"
      ],
      [
        "38085.7",
        "0.0018"
      ],
      [
        "38086.7",
        "0.0310"
      ],
      [
        "38088.2",
        "0.5303"
      ]
    ],
    "bids": [
      [
        "38073.7",
        "0.4993000000000000"
      ],
      [
        "38073.4",
        "0.4500"
      ],
      [
        "38073.3",
        "0.1179"
      ],
      [
        "38071.5",
        "0.2162"
      ]
    ],
    "timestamp": "1622102974025"
  }
}
```
