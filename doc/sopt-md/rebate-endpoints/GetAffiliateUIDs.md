# 获取代理邀请用户的UID列表

HTTP request 获取邀请用户的UID列表 (代理账户)

- GET /api/v2/rebate/affiliate/getAffiliateUIDs
权重(IP): 20, 权重(UID): 20

请求参数

请求示例

```bash
curl "https://api-spot.weex.com/api/v2/rebate/affiliate/getAffiliateUIDs" \   -H "ACCESS-KEY:*******" \   -H "ACCESS-SIGN:*******" \   -H "ACCESS-PASSPHRASE:*****" \   -H "ACCESS-TIMESTAMP:1659076670000" \   -H "locale:zh-CN" \   -H "Content-Type: application/json"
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
    "channelUserInfoItemList": [
      {
        "uid": "3066862172",
        "registerTime": "1749797913000",
        "kycResult": false,
        "inviteCode": "3lft",
        "firstTrade": "1738767425000",
        "lastTrade": "1744115178000"
      }
    ]
  },
  "timestamp": 1756101221336
}
```
