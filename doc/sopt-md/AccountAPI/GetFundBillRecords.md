# 获取资金账户账单流水

HTTP请求 获取资金账户账单流水

- POST /api/v2/account/fundingBills
权重(IP): 5, 权重(UID): 5

请求参数

请求示例

```bash
curl -X POST "https://api-spot.weex.com/api/v2/account/fundingBills" \   -H "ACCESS-KEY:*******" \   -H "ACCESS-SIGN:*******" \   -H "ACCESS-PASSPHRASE:*****" \   -H "ACCESS-TIMESTAMP:1659076670000" \   -H "locale:zh-CN" \   -H "Content-Type: application/json" \   -d '{"coinId": 1}'
```

返回参数

返回示例

```json
{
  "code": "00000",
  "msg": "success",
  "requestTime": 1759310301500,
  "data": {
    "total": 1,
    "pageSize": 10,
    "page": 1,
    "hasNextPage": false,
    "items": [
      {
        "billId": "59335865",
        "coinId": 2,
        "coinName": "USDT",
        "bizType": "transfer_in",
        "deltaAmount": "100.00000000",
        "afterAmount": "100.19000000",
        "fees": "0.00000000",
        "cTime": "1759306073919"
      }
    ]
  }
}
```
