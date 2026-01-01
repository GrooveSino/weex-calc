# 获取代理的直客交易与资金统计

HTTP request 获取直客交易与资金统计 (代理账户)

- GET /api/v2/rebate/affiliate/getChannelUserTradeAndAsset
权重(IP): 20, 权重(UID): 20

请求参数

请求示例

```bash
curl "https://api-spot.weex.com/api/v2/rebate/affiliate/getChannelUserTradeAndAsset" \   -H "ACCESS-KEY:*******" \   -H "ACCESS-SIGN:*******" \   -H "ACCESS-PASSPHRASE:*****" \   -H "ACCESS-TIMESTAMP:1659076670000" \   -H "locale:zh-CN" \   -H "Content-Type: application/json"
```

返回参数

返回示例

```json
{
  "code": "200",
  "data": {
    "pages": 1,
    "pageSize": 100,
    "total": 98,
    "records": [
      {
        "uid": "3066862172",
        "depositAmount": "0",
        "withdrawalAmount": "0",
        "spotTradingAmount": "0",
        "futuresTradingAmount": "0",
        "commission": "0"
      }
    ]
  },
  "timestamp": 1756102550140
}
```
