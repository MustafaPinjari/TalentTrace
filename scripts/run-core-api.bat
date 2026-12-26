@echo off
setlocal

pushd "%~dp0.." >nul
set "CORE_DIR=%CD%\services\core-api"
popd >nul

cd /d "%CORE_DIR%" || exit /b 1

if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] Python virtualenv not found at "%CORE_DIR%\.venv".
  echo Run: python -m venv .venv ^&^& .\.venv\Scripts\pip.exe install -r requirements.txt
  pause
  exit /b 1
)

set "SETTINGS_FLAG="
if /i "%~1"=="--sqlite" (
  set "SETTINGS_FLAG=--settings=config.settings_test"
  echo [INFO] Running Core API in SQLite mode ^(config.settings_test^).
) else (
  if not exist ".env" (
    if exist ".env.example" (
      copy ".env.example" ".env" >nul
      echo [INFO] Created services\core-api\.env from .env.example.
    )
  )
)

echo [1/4] Running Django system checks...
".venv\Scripts\python.exe" manage.py check %SETTINGS_FLAG%
if errorlevel 1 (
  echo [ERROR] Django system check failed.
  pause
  exit /b 1
)

echo [2/4] Applying database migrations...
".venv\Scripts\python.exe" manage.py migrate %SETTINGS_FLAG% --noinput
if errorlevel 1 (
  echo.
  echo [ERROR] PostgreSQL migration failed. Check PostgreSQL service, port, and password in services\core-api\.env.
  echo [TIP]   To launch immediately without PostgreSQL setup, run: scripts\start-demo.bat
  pause
  exit /b 1
)

echo [3/4] Ensuring demo workspace data is seeded...
".venv\Scripts\python.exe" manage.py seed_demo %SETTINGS_FLAG%
if errorlevel 1 (
  echo [ERROR] seed_demo failed.
  pause
  exit /b 1
)

echo [4/4] Starting Django Core API on http://localhost:8000 ...
echo       Health:  http://localhost:8000/api/v1/health/
echo       Swagger: http://localhost:8000/api/docs/
".venv\Scripts\python.exe" manage.py runserver 8000 %SETTINGS_FLAG%
