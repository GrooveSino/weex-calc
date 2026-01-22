# 获取成交明细

HTTP请求 获取成交的历史明细

- POST /api/v2/trade/fills
权重(IP): 5, 权重(UID): 5

请求参数

请求示例

```bash
curl -X POST "https://api-spot.weex.com/api/v2/trade/fills" \   -H "ACCESS-KEY:*******" \   -H "ACCESS-SIGN:*******" \   -H "ACCESS-PASSPHRASE:*****" \   -H "ACCESS-TIMESTAMP:1659076670000" \   -H "locale:zh-CN" \   -H "Content-Type: application/json" \   -d '{"symbol": "WXTUSDT_SPBL"}'
```

返回参数

返回示例

```json
{
  "code": "00000",
  "msg": "success",
  "requestTime": 1743750228305,
  "data": {
    "fillsOrderResultList": [
      {
        "accountId": "590105411156181178",
        "symbol": "WXTUSDT_SPBL",
        "baseCoin": "WXT",
        "quoteCoin": "USDT",
        "orderId": "602929507946463674",
        "fillId": "602929507971629498",
        "orderType": "",
        "side": "buy",
        "fillPrice": "",
        "fillQuantity": "10",
        "fillTotalAmount": "0.10476",
        "fees": "0.01",
        "cTime": "1743749596589"
      }
    ],
    "nextPage": false,
    "totals": 0
  }
}
```
