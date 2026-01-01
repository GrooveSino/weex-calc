# 账户频道

描述

订阅账户频道

请求参数

请求示例

```json
{
  "event": "subscribe",
  "channel": "account"
}
```

返回参数

订阅返回示例

```json
{
  "event": "subscribed",
  "channel": "account"
}
```

推送数据参数

推送返回示例

```json
{
  "type": "trade-event",
  "msg": {
    "msgEvent": "OrderUpdate",
    "version": 38,
    "data": {
      "accountAsset": [
        {
          "coinId": 1,
          "coinName": "BTC",
          "equity": "3.042645318000",
          "available": "3.042645318000",
          "frozen": "0"
        },
        {
          "coinId": 2,
          "coinName": "USDT",
          "equity": "79789.075015800",
          "available": "79789.075015800",
          "frozen": "0"
        }
      ]
    },
    "time": 1749044695720
  },
  "channel": "account",
  "event": "payload"
}
```
