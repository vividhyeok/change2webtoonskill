#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if command -v python3 >/dev/null 2>&1; then
  PY=python3
else
  PY=python
fi

echo "[Studytoon] Starting local webtoon viewer on http://127.0.0.1:8765 ..."
"$PY" viewer/server.py --host 127.0.0.1 --port 8765
