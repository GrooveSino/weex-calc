#!/usr/bin/env bash
set -euo pipefail

APP_JS=/opt/selkies/share/selkies-web/app.js

# Selkies normally assumes it is served at /. This keeps every browser request
# below a reverse-proxy prefix while preserving the runtime's webrtc stream id.
if ! grep -q 'SELKIES_PROXY_PREFIX' "$APP_JS"; then
  sed -i 's#var ScaleLoader = VueSpinner.ScaleLoader;#var ScaleLoader = VueSpinner.ScaleLoader;\n\nconst SELKIES_PROXY_PREFIX = window.location.pathname.replace(/\\/$/, "");\nconst SELKIES_STREAM_NAME = "webrtc";#' "$APP_JS"
  sed -i 's#appName: window.location.pathname.endsWith("/") && (window.location.pathname.split("/")\[1\]) || "webrtc",#appName: SELKIES_STREAM_NAME,#' "$APP_JS"
  sed -i 's#protocol + window.location.host + "/" + app.appName + "/signalling/"#protocol + window.location.host + SELKIES_PROXY_PREFIX + "/" + app.appName + "/signalling/"#g' "$APP_JS"
  sed -i 's#fetch("/publish/#fetch(SELKIES_PROXY_PREFIX + "/publish/#g' "$APP_JS"
  sed -i 's#fetch("/turn")#fetch(SELKIES_PROXY_PREFIX + "/turn")#' "$APP_JS"
fi

if ! grep -q 'SELKIES_VIDEO_READY' "$APP_JS"; then
  sed -i 's#webrtc.input.getCursorScaleFactor();#webrtc.input.getCursorScaleFactor();\n    // SELKIES_VIDEO_READY: the video stream is usable even without audio.\n    app.status = "connected";\n    app.loadingText = "";#' "$APP_JS"
fi
