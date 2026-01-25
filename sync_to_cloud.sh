#!/usr/bin/env sh
set -eu

REMOTE="weex-cloudserver:~/work/weex-calc"

rsync -avz --delete \
  --exclude ".git" \
  --exclude "/docs/" \
  --exclude "/doc/" \
  --exclude "/scripts/tampermonkey/scriptTransfer/latest/" \
  --exclude "/src/beta_v2/data/" \
  --filter='protect **/node_modules/' \
  --filter='protect __pycache__/' \
  --filter='protect **/__pycache__/' \
  --filter='protect .venv/' \
  --filter='protect /scripts/tampermonkey/scriptTransfer/latest/' \
  --filter='protect /docs/' \
  --filter='protect /doc/' \
  --filter='protect keysecret' \
  --filter='protect secret*/' \
  --filter='protect /data/' \
  --filter=':- .gitignore' \
  ./ "$REMOTE"/

rsync -avz ./src/beta_v2/data/ "$REMOTE"/src/beta_v2/data/
