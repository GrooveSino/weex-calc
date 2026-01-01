# 获取划转记录

HTTP请求

- GET /api/v2/account/transferRecords
权重(IP): 3, 权重(UID): 3

请求参数

请求示例

```bash
curl "https://api-spot.weex.com/api/v2/account/transferRecords?coinId=22" \   -H "ACCESS-KEY:*******" \   -H "ACCESS-SIGN:*******" \   -H "ACCESS-PASSPHRASE:*****" \   -H "ACCESS-TIMESTAMP:1659076670000" \   -H "locale:zh-CN" \   -H "Content-Type: application/json"
```

返回参数

返回示例

```json
{
  "code": "00000",
  "data": [
    {
      "coinName": "btc",
      "status": "SUCCESS",
      "toType": "USD_MIX",
      "toSymbol": "",
      "fromType": "CONTRACT",
      "fromSymbol": "BTC/USD",
      "amount": "1000.00000000",
      "tradeTime": "1631070374488"
    }
  ],
  "msg": "success",
  "requestTime": 1631608142260
}
```
