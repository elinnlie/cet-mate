@echo off
chcp 65001 >nul
rem CET Mate one-click launcher (Windows)
rem First run installs dependencies, builds frontend, generates secret key.
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python not found. Install Python 3.10+ from https://www.python.org/downloads/
  pause
  exit /b 1
)
where node >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Node.js not found. Install Node.js 18+ from https://nodejs.org/
  pause
  exit /b 1
)

if not exist ".venv" (
  echo [1/4] Creating Python virtual environment...
  python -m venv .venv
)

echo [2/4] Installing backend dependencies...
".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r backend\requirements.txt

if not exist "node_modules" (
  echo [3/4] Installing frontend dependencies...
  call npm install --silent
)

echo [4/4] Building frontend...
call npm run build --silent

if not exist "backend\.env" (
  for /f %%k in ('.venv\Scripts\python.exe -c "import secrets;print(secrets.token_hex(32))"') do set CETKEY=%%k
  > backend\.env echo APP_ENV=prod
  >> backend\.env echo SECRET_KEY=%CETKEY%
  echo Generated backend\.env with a random SECRET_KEY
)

echo.
echo Starting: http://127.0.0.1:8000
echo Close this window or press Ctrl+C to stop.
echo.
start "" http://127.0.0.1:8000

cd backend
"..\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
pause
