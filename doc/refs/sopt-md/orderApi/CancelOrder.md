# 撤单

HTTP请求 撤单操作

- POST /api/v2/trade/cancel-order
权重(IP): 2, 权重(UID): 3

请求参数

请求示例

```bash
curl -X POST "https://api-spot.weex.com/api/v2/trade/cancel-order" \   -H "ACCESS-KEY:*******" \   -H "ACCESS-SIGN:*" \   -H "ACCESS-PASSPHRASE:*" \   -H "ACCESS-TIMESTAMP:1659076670000" \   -H "locale:zh-CN" \   -H "Content-Type: application/json" \   -d '{"symbol": "WXTUSDT_SPBL","orderId": "602882076026339770"}'
```

返回参数

返回示例

```json
{
  "code": "00000",
  "msg": "success",
  "requestTime": 1743740792018,
  "data": {
    "order_id": "602882076026339770",
    "client_oid": null,
    "symbol": "WXTUSDT_SPBL",
    "result": true,
    "err_code": null,
    "err_msg": null
  }
}
```
