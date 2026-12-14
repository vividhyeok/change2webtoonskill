@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

set "NO_PAUSE=0"
if /i "%~1"=="--no-pause" set "NO_PAUSE=1"

echo [Studytoon] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python 3.10+ from https://www.python.org/
    if "%NO_PAUSE%"=="0" pause
    exit /b 1
)

echo [Studytoon] Ensuring workspace folders exist...
if not exist "input" mkdir "input"
if not exist "library" mkdir "library"

if not exist ".env" (
    if exist ".env.example" (
        copy /Y ".env.example" ".env" >nul
        echo [Studytoon] Created .env from .env.example ^(GEMINI_API_KEY is optional^).
    )
)

echo [Studytoon] Installing Python dependencies from requirements.txt...
python -m pip install --upgrade pip >nul 2>&1
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies.
    if "%NO_PAUSE%"=="0" pause
    exit /b 1
)

echo.
echo [OK] Studytoon local environment is ready!
echo - Optional: Add GEMINI_API_KEY in .env for fast API image generation.
echo - Run start.bat to open the local webtoon viewer ^(http://127.0.0.1:8765^).
if "%NO_PAUSE%"=="0" pause
