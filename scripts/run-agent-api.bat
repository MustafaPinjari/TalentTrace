@echo off
setlocal

pushd "%~dp0.." >nul
set "AGENT_DIR=%CD%\services\agent-api"
popd >nul

cd /d "%AGENT_DIR%" || exit /b 1

if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] Python virtualenv not found at "%AGENT_DIR%\.venv".
  echo Run: python -m venv .venv ^&^& .\.venv\Scripts\pip.exe install -r requirements.txt
  pause
  exit /b 1
)

if not exist ".env" (
  if exist ".env.example" (
    copy ".env.example" ".env" >nul
    echo [INFO] Created services\agent-api\.env from .env.example.
  )
)

echo Starting FastAPI Agent API on http://127.0.0.1:8001 ...
echo   Health:  http://127.0.0.1:8001/health
echo   Graph:   http://127.0.0.1:8001/api/v1/orchestration/graph
echo   Swagger: http://127.0.0.1:8001/docs
".venv\Scripts\python.exe" -m uvicorn app.main:app --reload --port 8001
