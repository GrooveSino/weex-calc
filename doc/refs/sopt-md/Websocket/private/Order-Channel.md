# 订单频道

描述

订阅订单频道

请求参数

请求示例

```json
{
  "event": "subscribe",
  "channel": "orders"
}
```

返回参数

订阅返回示例

```json
{
  "event": "subscribed",
  "channel": "orders"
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
      "order": [
        {
          "id": "625138763307155610",
          "symbolName": "BTCUSDT_SPBL",
          "baseCoin": "BTC",
          "quoteCoin": "USDT",
          "orderSide": "BUY",
          "price": "0",
          "size": "0",
          "value": "100.0000000",
          "clientOrderId": "1749044695347g1xrdKa2xuDzbDHgTTkbubUoRd3x7s9c2I2mdtdj5qt7M6Evz5m",
          "type": "MARKET",
          "timeInForce": "IMMEDIATE_OR_CANCEL",
          "reduceOnly": false,
          "triggerPrice": "0",
          "orderSource": "UNKNOWN_ORDER_SOURCE",
          "openTpslParentOrderId": "0",
          "isSetOpenTp": false,
          "isSetOpenSl": false,
          "takerFeeRate": "0.001",
          "makerFeeRate": "0",
          "feeDiscount": "1",
          "takerFeeDiscount": "1",
          "makerFeeDiscount": "1",
          "status": "FILLED",
          "triggerTime": "0",
          "triggerPriceTime": "0",
          "triggerPriceValue": "0",
          "cancelReason": "UNKNOWN_ORDER_CANCEL_REASON",
          "latestFillPrice": "105008.0",
          "maxFillPrice": "105008.0",
          "minFillPrice": "105008.0",
          "cumFillSize": "0.000952",
          "cumFillValue": "99.9676160",
          "cumFillFee": "0.00000095",
          "createdTime": "1749044695689",
          "updatedTime": "1749044695720"
        }
      ]
    },
    "time": 1749044695720
  },
  "channel": "orders",
  "event": "payload"
}
```
