# 按币对撤单

HTTP请求 按币对撤单

- POST /api/v2/trade/cancel-symbol-order
权重(IP): 5, 权重(UID): 8

请求参数

请求示例

```bash
curl -X POST "https://api-spot.weex.com/api/v2/trade/cancel-symbol-order" \   -H "ACCESS-KEY:*******" \   -H "ACCESS-SIGN:*" \   -H "ACCESS-PASSPHRASE:*" \   -H "ACCESS-TIMESTAMP:1659076670000" \   -H "locale:zh-CN" \   -H "Content-Type: application/json" \   -d '{"symbol": "WXTUSDT_SPBL"   }'
```

返回参数

返回示例

```json
{
  "code": "00000",
  "msg": "success",
  "requestTime": 1743748830875,
  "data": {
    "successList": [
      "602926152964637114"
    ],
    "failureList": [
      {
        "errMsg": "FAILED_ORDER_NOT_FOUND",
        "orderId": "602914146790408634"
      }
    ]
  }
}
```
