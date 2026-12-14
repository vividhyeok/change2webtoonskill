#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "[Studytoon] Checking Python installation..."
if command -v python3 >/dev/null 2>&1; then
  PY=python3
elif command -v python >/dev/null 2>&1; then
  PY=python
else
  echo "[ERROR] Python 3.10+ is required. Install it from https://www.python.org/"
  exit 1
fi

mkdir -p input library

if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  cp ".env.example" ".env"
  echo "[Studytoon] Created .env from .env.example (GEMINI_API_KEY is optional)."
fi

echo "[Studytoon] Installing Python dependencies from requirements.txt..."
"$PY" -m pip install --upgrade pip >/dev/null 2>&1 || true
"$PY" -m pip install -r requirements.txt

echo ""
echo "[OK] Studytoon local environment is ready!"
echo "- Optional: Add GEMINI_API_KEY in .env for fast API image generation."
echo "- Run ./start.sh to open the local webtoon viewer (http://127.0.0.1:8765)."
