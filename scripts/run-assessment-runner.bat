@echo off
setlocal

pushd "%~dp0.." >nul
set "RUNNER_DIR=%CD%\services\assessment-runner"
popd >nul

cd /d "%RUNNER_DIR%" || exit /b 1

if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] Python virtualenv not found at "%RUNNER_DIR%\.venv".
  echo Run: python -m venv .venv ^&^& .\.venv\Scripts\pip.exe install -r requirements.txt
  pause
  exit /b 1
)

echo Starting Assessment Runner on http://127.0.0.1:8002 ...
echo   Health: http://127.0.0.1:8002/health
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8002
if errorlevel 1 (
  echo [ERROR] Assessment Runner exited with error.
  pause
  exit /b 1
)
