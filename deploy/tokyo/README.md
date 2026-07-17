# Tokyo Deployment

The Tokyo host uses the LinuxServer Chromium image pinned to its KasmVNC branch.
The image tag must remain `kasm`: `latest` migrated to Selkies in July 2026.

This deployment keeps all operational ports on the server loopback interface:

- KasmVNC Chromium GUI: `127.0.0.1:3000`
- DOM collector: `127.0.0.1:9876`
- Beta v2 dashboard: `127.0.0.1:5888`
- Minimal API: `127.0.0.1:9030`

Access them from the local machine through one SSH tunnel:

```bash
ssh -N tokyo-cloudserver \
  -L 3000:127.0.0.1:3000 \
  -L 5888:127.0.0.1:5888 \
  -L 9030:127.0.0.1:9030 \
  -L 9876:127.0.0.1:9876
```

Open `http://127.0.0.1:3000` locally to operate Chromium. The profile persists
in `runtime/chromium`.

Install Tampermonkey inside this Chromium profile, then install `scripts/tampermonkey/weex-market-float.user.js`. Change its two endpoints to:

```js
endpoint: "http://127.0.0.1:9876/tick",
statusEndpoint: "http://127.0.0.1:9876/status",
```

Log in to WEEX manually and keep separate BTCUSDT and ETHUSDT futures tabs open. Enable `Start storage` in each floating panel.

Raw ticks and computed records are retained for three days. The v2 memory log is
written to `runtime/data/beta_v2_mem.log`.
