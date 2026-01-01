# 获取订单详情

HTTP请求 根据订单id或者自定义id获取订单

- POST /api/v2/trade/orderInfo
权重(IP): 2, 权重(UID): 2

请求参数

请求示例

```bash
curl -X POST "https://api-spot.weex.com/api/v2/trade/orderInfo" \   -H "ACCESS-KEY:*******" \   -H "ACCESS-SIGN:*" \   -H "ACCESS-PASSPHRASE:*" \   -H "ACCESS-TIMESTAMP:1659076670000" \   -H "locale:zh-CN" \   -H "Content-Type: application/json" \   -d '{"orderId": "602928955330134458"}'
```

返回参数

返回示例

```json
{
  "code": "00000",
  "msg": "success",
  "requestTime": 1743754256238,
  "data": [
    {
      "accountId": "590105411156181178",
      "symbol": "WXTUSDT_SPBL",
      "orderId": "602928955330134458",
      "clientOrderId": "202504041451014391743749461316",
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
      "cTime": "1743749464829",
      "uTime": "1743749464834"
    }
  ]
}
```
