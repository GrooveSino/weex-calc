# 深度频道

描述

获取深度数据

订阅成功后，会直接推送一次全量数据(depthType=SNAPSHOT)，后续推送为增量数据(depthType=CHANGED)

请求参数

depth 参数

请求示例

```json
{
  "event": "subscribe",
  "channel": "depth.BTCUSDT_SPBL.15"
}
```

返回参数

订阅返回示例

```json
{
  "event": "subscribed",
  "channel": "depth.BTCUSDT_SPBL.15"
}
```

推送数据参数

推送返回示例

```json
{
  "event": "payload",
  "channel": "depth.BTCUSDT_SPBL.15",
  "data": [
    {
      "startVersion": "3644174246",
      "endVersion": "3644174270",
      "level": 15,
      "depthType": "CHANGED",
      "symbol": "BTCUSDT_SPBL",
      "asks": [
        {
          "price": "103436.1",
          "size": "0.91500"
        },
        {
          "price": "103436.3",
          "size": "1.95800"
        },
        {
          "price": "103436.5",
          "size": "0"
        },
        {
          "price": "103436.6",
          "size": "1.08300"
        },
        {
          "price": "103436.7",
          "size": "7.64700"
        },
        {
          "price": "103436.9",
          "size": "7.23100"
        },
        {
          "price": "103437.0",
          "size": "0"
        },
        {
          "price": "103437.2",
          "size": "0"
        }
      ],
      "bids": [
        {
          "price": "103435.9",
          "size": "2.40500"
        },
        {
          "price": "103435.7",
          "size": "0"
        },
        {
          "price": "103435.6",
          "size": "0.32700"
        },
        {
          "price": "103435.5",
          "size": "0"
        },
        {
          "price": "103435.2",
          "size": "3.19400"
        },
        {
          "price": "103434.8",
          "size": "10.25000"
        },
        {
          "price": "103434.5",
          "size": "11.13900"
        }
      ]
    }
  ]
}
```
