# K线频道

描述

订单K线频道

请求参数

priceType 参数

interval 参数

请求示例

```json
{
  "event": "subscribe",
  "channel": "kline.LAST_PRICE.BTCUSDT_SPBL.MINUTE_1"
}
```

返回参数

订阅返回示例

```json
{
  "event": "subscribed",
  "channel": "kline.LAST_PRICE.BTCUSDT_SPBL.MINUTE_1"
}
```

推送数据参数

推送返回示例

```json
{
  "event": "payload",
  "type": "change",
  "channel": "kline.LAST_PRICE.BTCUSDT_SPBL.MINUTE_1",
  "data": [
    {
      "symbol": "BTCUSDT_SPBL",
      "klineTime": "1748940300000",
      "size": "0.000450",
      "value": "47.2245641",
      "high": "104943.5",
      "low": "104943.4",
      "open": "104943.4",
      "close": "104943.5"
    }
  ]
}
```
