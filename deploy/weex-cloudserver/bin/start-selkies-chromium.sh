#!/usr/bin/env bash
set -euo pipefail

SELKIES_DIR=/opt/selkies
PROFILE=/home/groove/selkies-chromium-profile
DISPLAY=:20

mkdir -p "$PROFILE" /tmp/selkies-runtime
rm -f /tmp/.X20-lock /tmp/.X11-unix/X20

export DISPLAY
export XDG_RUNTIME_DIR=/tmp/selkies-runtime
export PULSE_RUNTIME_PATH="$XDG_RUNTIME_DIR/pulse"
export PULSE_SERVER="unix:$PULSE_RUNTIME_PATH/native"

Xvfb "$DISPLAY" -screen 0 1920x1080x24 +extension COMPOSITE +extension DAMAGE \
  +extension GLX +extension RANDR +extension RENDER +extension MIT-SHM +extension XFIXES \
  +extension XTEST +iglx +render -nolisten tcp -ac -noreset -shmem >/tmp/Xvfb-selkies.log 2>&1 &
XVFB_PID=$!
trap 'kill "$XVFB_PID" 2>/dev/null || true' EXIT

until [ -S /tmp/.X11-unix/X20 ]; do sleep 0.2; done
"$SELKIES_DIR/selkies-gstreamer-resize-run" 1920x1080

google-chrome-stable \
  --no-first-run \
  --no-default-browser-check \
  --noerrdialogs \
  --disable-session-crashed-bubble \
  --disable-notifications \
  --disable-dev-shm-usage \
	--disable-background-timer-throttling \
	--disable-backgrounding-occluded-windows \
	--disable-renderer-backgrounding \
  --force-device-scale-factor=1 \
  --remote-debugging-address=127.0.0.1 \
  --remote-debugging-port=9223 \
  --window-position=0,0 \
  --window-size=1920,1080 \
  --start-maximized \
  --user-data-dir="$PROFILE" \
  'https://www.weex.com/futures' >/tmp/chromium-selkies.log 2>&1 &

exec "$SELKIES_DIR/selkies-gstreamer-run" \
  --addr=127.0.0.1 \
  --port=8080 \
  --enable_https=false \
  --enable_basic_auth=false \
  --encoder=x264enc \
  --enable_resize=false
