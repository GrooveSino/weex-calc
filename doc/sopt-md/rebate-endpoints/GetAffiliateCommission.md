# 获取代理返佣记录

HTTP request 获取返佣记录 (代理账户)

- GET /api/v2/rebate/affiliate/getAffiliateCommission
权重(IP): 20, 权重(UID): 20

请求参数

请求示例

```bash
curl "https://api-spot.weex.com/api/v2/rebate/affiliate/getAffiliateCommission" \   -H "ACCESS-KEY:*******" \   -H "ACCESS-SIGN:*******" \   -H "ACCESS-PASSPHRASE:*****" \   -H "ACCESS-TIMESTAMP:1659076670000" \   -H "locale:zh-CN" \   -H "Content-Type: application/json"
```

返回参数

返回示例

```json
{
  "code": "200",
  "data": {
    "pages": 3,
    "pageSize": 100,
    "total": 1014,
    "channelCommissionInfoItems": [
      {
        "uid": "4667776811",
        "dealTime": "1755687731913",
        "coin": "USDT",
        "fee": "0.682571",
        "commission": "0.0682571",
        "rate": "0.1",
        "symbol": "cmt_btcusdt",
        "sourceType": 1,
        "takerAmount": "1137.619",
        "makerAmount": "0"
      }
    ]
  },
  "timestamp": 1756103438804
}
```
