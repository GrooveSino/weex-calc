# 获取历史委托列表

HTTP请求 获取历史委托列表

- POST /api/v2/trade/history
权重(IP): 10, 权重(UID): 10

请求参数

请求示例

```bash
curl -X POST "https://api-spot.weex.com/api/v2/trade/history" \   -H "ACCESS-KEY:*******" \   -H "ACCESS-SIGN:*" \   -H "ACCESS-PASSPHRASE:*" \   -H "ACCESS-TIMESTAMP:1659076670000" \   -H "locale:zh-CN" \   -H "Content-Type: application/json" \   -d '{"symbol": "WXTUSDT_SPBL"}'
```

返回参数

返回示例

```json
{
  "code": "00000",
  "msg": "success",
  "requestTime": 1743755234949,
  "data": {
    "orderInfoResultList": [
      {
        "accountId": "590105411156181178",
        "symbol": "WXTUSDT_SPBL",
        "orderId": "602941812964852154",
        "clientOrderId": "202504040742105191743752530280",
        "price": "100.000000",
        "quantity": "10",
        "orderType": "limit",
        "side": "sell",
        "status": "open",
        "latestFillPrice": "0",
        "maxFillPrice": "0",
        "minFillPrice": "0",
        "fillQuantity": "0",
        "fillTotalAmount": "0",
        "cTime": "1743752530328",
        "uTime": "1743752530334"
      }
    ],
    "nextPage": true,
    "totals": 0
  }
}
```
