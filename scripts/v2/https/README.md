# Beta v2 HTTPS (Minimal)

This folder contains a minimal HTTPS surface for Beta v2 and small clients.

## Endpoints

- `GET https://grve.me/api/minimal`
  - Requires header: `X-Auth: <keysecret>`

## Response payload

The minimal endpoint returns only the summary fields needed by dashboards or scripts:

```json
{
  "ts": 1768228586.651334,
  "summary": {
    "ts": 1768228586.4418178,
    "ts_iso": "2026-01-12T22:36:26.441818+08:00",
    "beta_final": 0.4675226614143342,
    "beta_final_raw": 0.47270435691371776,
    "confidence": 0.7996969361805156,
    "epsilon_final": -0.00000123,
    "sigma_final": 0.00012172783112281469
  }
}
```

## Field meaning (summary)

- `ts`: server response time (unix seconds)
- `ts_iso`: latest beta_v2 record timestamp (ISO +08:00)
- `beta_final`: EMA-smoothed final beta
- `beta_final_raw`: raw blended beta before EMA
- `confidence`: blended correlation (rho_final)
- `epsilon_final`: blended residual (weighted by window weights)
- `sigma_final`: blended residual std (weighted)

## Auth

The server reads `keysecret` and checks the `X-Auth` header. If missing or invalid, it returns:

```json
{"error":"unauthorized"}
```
