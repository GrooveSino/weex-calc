# 成交明细

描述

订阅成交明细信息

请求参数

请求示例

```json
{
  "event": "subscribe",
  "channel": "fill"
}
```

返回参数

订阅返回示例

```json
{
  "event": "subscribed",
  "channel": "fill"
}
```

推送数据参数

推送返回示例

```json
{
  "type": "trade-event",
  "channel": "fill",
  "msg": {
    "msgEvent": "OrderUpdate",
    "version": 38,
    "data": {
      "orderFillTransaction": [
        {
          "id": "625138763437179034",
          "symbolName": "BTCUSDT_SPBL",
          "baseCoin": "BTC",
          "quoteCoin": "USDT",
          "orderId": "625138763307155610",
          "orderSide": "BUY",
          "fillSize": "0.000952",
          "fillValue": "99.9676160",
          "fillFee": "0.00000095",
          "direction": "TAKER",
          "createdTime": "1749044695720",
          "updatedTime": "1749044695720"
        }
      ]
    },
    "time": 1749044695720
  },
  "event": "payload"
}
```
