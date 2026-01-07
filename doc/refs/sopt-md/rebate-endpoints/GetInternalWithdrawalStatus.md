# 获取内部转账记录

HTTP request 获取内部转账记录

- GET /api/v2/rebate/affiliate/getInternalWithdrawalStatus
权重(IP): 100, 权重(UID): 100

请求参数

请求示例

```bash
curl "https://api-spot.weex.com/api/v2/rebate/affiliate/getInternalWithdrawalStatus" \   -H "ACCESS-KEY:*******" \   -H "ACCESS-SIGN:*******" \   -H "ACCESS-PASSPHRASE:*****" \   -H "ACCESS-TIMESTAMP:1659076670000" \   -H "locale:zh-CN" \   -H "Content-Type: application/json"
```

返回参数

返回示例

```json
{
  "total": 2,
  "code": "200",
  "list": [
    {
      "fromUserId": 4382293191,
      "toUserId": 1626721110,
      "withdrawId": "1295851890224222208",
      "coin": "USDT",
      "status": "SUCCESS",
      "amount": "0.1000000000000000",
      "createTime": 1744681087070,
      "updateTime": 1744681087118
    }
  ],
  "timestamp": 1744681131280
}
```
