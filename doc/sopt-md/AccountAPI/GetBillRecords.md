# 获取现货账户账单流水

HTTP请求 获取现货账户账单流水

- POST /api/v2/account/bills
权重(IP): 5, 权重(UID): 5

请求参数

请求示例

```bash
curl -X POST "https://api-spot.weex.com/api/v2/account/bills" \   -H "ACCESS-KEY:*******" \   -H "ACCESS-SIGN:*******" \   -H "ACCESS-PASSPHRASE:*****" \   -H "ACCESS-TIMESTAMP:1659076670000" \   -H "locale:zh-CN" \   -H "Content-Type: application/json" \   -d '{"coinId": 1}'
```

返回参数

返回示例

```json
{
  "code": "00000",
  "msg": "success",
  "requestTime": 1743732387987,
  "data": [
    {
      "billId": "601797854712824762",
      "coinId": 1,
      "coinName": "BTC",
      "bizType": "transfer_in",
      "fillSize": "0",
      "fillValue": "0",
      "deltaAmount": "0.0040000000000000",
      "afterAmount": "0.0040000000000000",
      "fees": "0",
      "cTime": "1743479789427"
    }
  ]
}
```
