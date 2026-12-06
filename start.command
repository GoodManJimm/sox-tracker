#!/bin/bash
# SOX 半導體 25 大成分股即時追蹤 — 一鍵啟動
cd "$(dirname "$0")" || exit 1
PORT="${PORT:-8787}"

if command -v python3 >/dev/null 2>&1; then
  PY=python3
elif [ -x "$HOME/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/bin/python3" ]; then
  PY="$HOME/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/bin/python3"
else
  echo "找不到 Python 3，請先安裝（https://www.python.org/downloads/）"
  read -r -p "按 Enter 鍵結束…"
  exit 1
fi

echo "啟動 SOX 追蹤伺服器：http://localhost:$PORT"
( sleep 1.5; open "http://localhost:$PORT" ) &
exec "$PY" server.py "$PORT"
