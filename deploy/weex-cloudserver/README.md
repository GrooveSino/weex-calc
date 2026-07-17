# WEEX Cloudserver Deployment

Production market data now comes directly from the public WEEX WebSocket through
the `vendor/weex-autotrade` submodule. It no longer depends on Chromium,
Tampermonkey, the DOM collector, or an account API key.

Runtime paths on the server:

- Project: `/home/groove/apps/weex-calc`
- Tick database: `/home/groove/apps/weex-calc/data/weex.db`
- Collector venv: `/home/groove/apps/weex-calc/.venv-market`
- Collector service: `weex-market-collector.service`
- Beta service: `weex-beta-v2.service`

The collector writes `BTCUSDT` and `ETHUSDT` in one SQLite transaction with a
shared capture timestamp every second. It cleans rows older than 12 hours every
five minutes. The command only uses public market endpoints, so `/dev/null` is
passed as its explicit env file to prevent accidental credential loading.

The old `weex-dom-collector.service`, `weex-docker-collector-proxy.service`, and
`weex-chromium` container are disabled/stopped after migration. Their files are
retained only as a rollback path.
