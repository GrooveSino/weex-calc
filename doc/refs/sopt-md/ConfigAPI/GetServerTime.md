# 获取服务器时间

HTTP请求 获得服务器当前时间戳

- GET /api/v2/public/time
权重(IP): 1

请求参数

NONE

请求示例

```bash
curl "https://api-spot.weex.com/api/v2/public/time"
```

返回参数

返回示例

```json
{
  "code": "00000",
  "msg": "success",
  "requestTime": 1622097118135,
  "data": 1622097118134
}
```
