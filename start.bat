@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo [Studytoon] Starting local webtoon viewer on http://127.0.0.1:8765 ...
python viewer\server.py --host 127.0.0.1 --port 8765
pause
