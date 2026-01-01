# 批量下单

HTTP请求 批量下单

- POST /api/v2/trade/batch-orders
权重(IP): 5, 权重(UID): 10

请求参数

- orderList参数
请求示例

```bash
curl -X POST "https://api-spot.weex.com/api/v2/trade/batch-orders" \   -H "ACCESS-KEY:*******" \   -H "ACCESS-SIGN:*******" \   -H "ACCESS-PASSPHRASE:*****" \   -H "ACCESS-TIMESTAMP:1659076670000" \   -H "locale:zh-CN" \   -H "Content-Type: application/json" \   -d '{"symbol": "BTCUSDT_SPBL",	"orderList": [{		"side": "sell",		"orderType": "limit",		"force": "normal",		"price": "100000",		"quantity": "1",		"clientOrderId": "202504041144444401743738284072"	}]}'
```

返回参数

返回示例

```json
{
  "code": "00000",
  "msg": "success",
  "requestTime": 1743738287975,
  "data": {
    "resultList": [
      {
        "orderId": 602882076026339770,
        "clientOrderId": "202504041144444401743738284072"
      }
    ]
  }
}
```
