# 平台成交详情频道

描述

平台成交频道(taker订单)

请求参数

请求示例

```json
{
  "event": "subscribe",
  "channel": "trades.BTCUSDT_SPBL"
}
```

返回参数

订阅返回示例

```json
{
  "event": "subscribed",
  "channel": "trades.BTCUSDT_SPBL"
}
```

推送数据参数

推送返回示例

```json
{
  "event": "payload",
  "channel": "trades.BTCUSDT_SPBL",
  "data": [
    {
      "time": "1748940376651",
      "price": "104920.1",
      "size": "0.178186",
      "value": "18695.2929386",
      "buyerMaker": true
    }
  ]
}
```
