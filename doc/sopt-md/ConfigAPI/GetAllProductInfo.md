# API交易对

HTTP请求 获取平台可API交易的交易对

- GET /api/v2/public/products
权重(IP): 1

请求参数

NONE

请求示例

```bash
curl "https://api-spot.weex.com/api/v2/public/products"
```

返回参数

返回示例

```json
{
  "code": "00000",
  "data": [
    "ETHUSDC_SPBL",
    "BTCUSDT_SPBL"
  ],
  "msg": "success",
  "requestTime": "1743647243696"
}
```
