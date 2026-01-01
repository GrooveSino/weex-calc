# 行情频道

描述

获取产品的最新成交价、买一价、卖一价和24小时交易量等信息，有变化（成交、买一卖一发）时：100ms 至 300ms

请求参数

请求示例

```json
{
  "event": "subscribe",
  "channel": "ticker.BTCUSDT_SPBL"
}
```

返回参数

订阅返回示例

```json
{
  "event": "subscribed",
  "channel": "ticker.BTCUSDT_SPBL"
}
```

推送数据参数

推送返回示例

```json
{
  "event": "payload",
  "channel": "ticker.BTCUSDT_SPBL",
  "data": [
    {
      "symbol": "BTCUSDT_SPBL",
      "priceChange": "325.3",
      "priceChangePercent": "0.003100",
      "trades": "20894",
      "size": "15930.189169",
      "value": "1670098071.4896045",
      "high": "106500.0",
      "low": "93128.9",
      "lastPrice": "105252.1",
      "markPrice": "0"
    }
  ]
}
```
