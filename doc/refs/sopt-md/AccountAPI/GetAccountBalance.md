# 获取账户资产

HTTP请求 获取账户资产

- GET /api/v2/account/assets
权重(IP): 5, 权重(UID): 5

请求参数

NONE

请求示例

```bash
curl "https://api-spot.weex.com/api/v2/account/assets" \   -H "ACCESS-KEY:*******" \   -H "ACCESS-SIGN:*******" \   -H "ACCESS-PASSPHRASE:*****" \   -H "ACCESS-TIMESTAMP:1659076670000" \   -H "locale:zh-CN" \   -H "Content-Type: application/json"
```

返回参数

返回示例

```json
{
  "code": "00000",
  "msg": "success",
  "requestTime": 1743729400189,
  "data": [
    {
      "coinId": 1,
      "coinName": "BTC",
      "available": "0.0040000000000000",
      "frozen": "0",
      "equity": "0.0040000000000000"
    },
    {
      "coinId": 2,
      "coinName": "USDT",
      "available": "10000999657.8927028500000000",
      "frozen": "0",
      "equity": "10000999657.8927028500000000"
    }
  ]
}
```
