# 内部转账

HTTP request 内部转账

- POST /api/v2/rebate/affiliate/internalWithdrawal
权重(IP): 100, 权重(UID): 100

请求参数

请求示例

```bash
curl -X POST "https://api-spot.weex.com/api/v2/rebate/affiliate/internalWithdrawal" \   -H "ACCESS-KEY:*******" \   -H "ACCESS-SIGN:*******" \   -H "ACCESS-PASSPHRASE:*****" \   -H "ACCESS-TIMESTAMP:1659076670000" \   -H "locale:zh-CN" \   -H "Content-Type: application/json" \   -d '{	"toUserId": "11111111",	"coin": "USDT",	"amount": "1",	"fromAccountType": "SPOT",	"toAccountType": "SPOT"}'
```

返回参数

返回示例

```json
{
  "code": "200",
  "id": "1295851890224222208",
  "timestamp": 1744681087121
}
```
