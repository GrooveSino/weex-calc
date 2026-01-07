# 查询子代理数据（代理账户）

HTTP request 查询子代理交易量、手续费与佣金数据（代理账户）

- POST /api/v2/rebate/affiliate/querySubChannelTransactions
权重(IP): 10, 权重(UID): 10

请求参数

请求示例

```bash
curl -X POST "https://api-spot.weex.com/api/v2/rebate/affiliate/querySubChannelTransactions" \   -H "ACCESS-KEY:*******" \   -H "ACCESS-SIGN:*******" \   -H "ACCESS-PASSPHRASE:*****" \   -H "ACCESS-TIMESTAMP:1659076670000" \   -H "locale:zh-CN" \   -H "Content-Type: application/json" \   -d '{    "startTime": null,    "endTime": null,    "productType": "FUTURES"}'
```

返回参数

返回示例

```json
{
  "code": "00000",
  "msg": "success",
  "requestTime": 1756084752479,
  "data": {
    "records": [
      {
        "subAffiliateUid": "6424873609",
        "productType": "FUTURES",
        "date": "2025-08-20",
        "tradingVolume": "2698.099",
        "netTradingFee": "1.70343",
        "paidCommission": "1.362744"
      }
    ],
    "total": 1,
    "size": 10,
    "current": 1,
    "pages": 1
  }
}
```
