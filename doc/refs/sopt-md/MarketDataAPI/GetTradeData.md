# 获取成交数据

HTTP请求 获取成交数据

- GET /api/v2/market/fills
权重(IP): 5

请求参数

请求示例

```bash
curl "https://api-spot.weex.com/api/v2/market/fills?symbol=BTCUSDT_SPBL&limit=1"
```

返回参数

返回示例

```json
{
  "code": "00000",
  "msg": "success",
  "requestTime": 1743668717640,
  "data": [
    {
      "symbol": "BTCUSDT_SPBL",
      "tradeId": "778a5376-a0b6-4c8f-ab64-dd6ea40f896e",
      "fillTime": 1743668713364,
      "fillPrice": "83609.7",
      "fillQuantity": "0.00011400",
      "tradeValue": "9.531505800",
      "bestMatch": true,
      "buyerMaker": true
    }
  ]
}
```
