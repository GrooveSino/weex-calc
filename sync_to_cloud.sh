#!/usr/bin/env sh
set -eu

REMOTE="weex-cloudserver:~/work/weex-calc"

rsync -avz --delete \
  --exclude ".git" \
  --filter='protect __pycache__/' \
  --filter='protect **/__pycache__/' \
  --filter='protect .venv/' \
  --filter='protect keysecret' \
  --filter='protect secret*/' \
  --filter='protect data/' \
  --filter=':- .gitignore' \
  ./ "$REMOTE"/
