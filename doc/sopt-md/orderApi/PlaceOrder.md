# 下单

HTTP请求 下单接口

- POST /api/v2/trade/orders
权重(IP): 2, 权重(UID): 5

请求参数

请求示例

```bash
curl -X POST "https://api-spot.weex.com/api/v2/trade/orders" \   -H "ACCESS-KEY:*******" \   -H "ACCESS-SIGN:*******" \   -H "ACCESS-PASSPHRASE:*****" \   -H "ACCESS-TIMESTAMP:1659076670000" \   -H "locale:zh-CN" \   -H "Content-Type: application/json" \   -d '{	"symbol": "BTCUSDT_SPBL",	"side": "buy",	"orderType": "market",	"force": "normal",	"price": "0",	"quantity": "10",	"clientOrderId": "202504041121509751743736910566"}'
```

返回参数

返回示例

```json
{
  "code": "00000",
  "msg": "success",
  "requestTime": 1743736915184,
  "data": {
    "orderId": 602876318261969338,
    "clientOrderId": "202504041121509751743736910566"
  }
}
```
