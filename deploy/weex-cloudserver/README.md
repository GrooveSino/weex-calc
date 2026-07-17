# WEEX Cloudserver Chromium

This deployment runs `lscr.io/linuxserver/chromium:latest`, which includes the
LinuxServer Selkies remote desktop stack. Caddy exposes the container's HTTPS
viewer through a scoped, HttpOnly session cookie from a one-time URL token.

Runtime paths on the server:

- Container profile: `runtime/chromium` beside `docker-compose.yml`
- Container HTTPS viewer: `127.0.0.1:3001`
- Docker host gateway: `172.17.0.1` (`host.docker.internal` inside Chromium)
- Bridge proxy service: `weex-docker-collector-proxy.service`

The DOM collector remains on `127.0.0.1:9876`. The bridge proxy exposes it only
on Docker's private gateway address, so the Tampermonkey script uses
`http://host.docker.internal:9876` without exposing the collector on the public
network. The Caddy reverse proxy must retain the `SUBFOLDER` path and proxy to
`https://127.0.0.1:3001` with upstream TLS verification disabled because the
container uses a self-signed certificate.

After signing into WEEX in the new Chromium profile, install the collector
script from `https://weex.grve.me/weex-market-float.user.js`, then enable
storage separately in the BTCUSDT and ETHUSDT tabs.
