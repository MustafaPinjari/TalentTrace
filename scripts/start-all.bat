@echo off
setlocal

pushd "%~dp0.." >nul
set "ROOT_DIR=%CD%"
popd >nul

set "CORE_ARG="
if /i "%~1"=="--sqlite" set "CORE_ARG=--sqlite"

echo Launching TalentTrace services in separate windows...
echo   - Core API:  http://localhost:8000/api/docs/
echo   - Agent API: http://127.0.0.1:8001/docs
echo   - Web App:   http://localhost:3000
echo.

start "TalentTrace Core API (8000)" cmd /k ""%ROOT_DIR%\scripts\run-core-api.bat" %CORE_ARG%"
start "TalentTrace Agent API (8001)" cmd /k ""%ROOT_DIR%\scripts\run-agent-api.bat""
start "TalentTrace Web App (3000)" cmd /k ""%ROOT_DIR%\scripts\run-web.bat""

echo Done. To also launch the Flutter mobile app, run: scripts\run-mobile.bat
