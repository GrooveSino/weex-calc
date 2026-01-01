# 币种基础信息

HTTP请求 获取平台所有币种信息

- GET /api/v2/public/currencies
权重(IP): 1

请求参数

NONE

请求示例

```bash
curl "https://api-spot.weex.com/api/v2/public/currencies"
```

返回参数

返回示例

```json
{
  "code": "00000",
  "msg": "success",
  "requestTime": 1622097139437,
  "data": [
    {
      "coinId": "1",
      "coinName": "BTC",
      "transfer": "true",
      "chains": [
        {
          "chain": null,
          "needTag": "false",
          "withdrawAble": "true",
          "rechargeAble": "true",
          "withdrawFee": "0.005",
          "depositConfirm": "1",
          "withdrawConfirm": "1",
          "minDepositAmount": "0.001",
          "minWithdrawAmount": "0.001",
          "browserUrl": "https://blockchair.com/bitcoin/testnet/transaction/"
        }
      ]
    },
    {
      "coinId": "2",
      "coinName": "USDT",
      "transfer": "true",
      "chains": [
        {
          "chain": "ERC20",
          "needTag": "false",
          "withdrawAble": "true",
          "rechargeAble": "true",
          "withdrawFee": "0.01",
          "depositConfirm": "12",
          "withdrawConfirm": "1",
          "minDepositAmount": "0.1",
          "minWithdrawAmount": "0.1",
          "browserUrl": "https://ropsten.etherscan.io/tx/"
        }
      ]
    }
  ]
}
```
