@echo off
setlocal

pushd "%~dp0.." >nul
set "ROOT_DIR=%CD%"
popd >nul

set "CORE_ARG="
set "LAUNCH_MOBILE=0"
for %%A in (%*) do (
  if /i "%%~A"=="--sqlite" set "CORE_ARG=--sqlite"
  if /i "%%~A"=="--with-mobile" set "LAUNCH_MOBILE=1"
)

echo Launching TalentTrace services in separate windows...
echo   - Core API:          http://127.0.0.1:8000/api/docs/
echo   - Agent API:         http://127.0.0.1:8001/docs
echo   - Assessment Runner: http://127.0.0.1:8002/health
echo   - Web App:           http://localhost:3000
if "%LAUNCH_MOBILE%"=="1" echo   - Mobile:            Flutter Companion App ^(http://localhost:8090^)
echo.

start "TalentTrace Core API (8000)" cmd /k call "%ROOT_DIR%\scripts\run-core-api.bat" %CORE_ARG%
start "TalentTrace Agent API (8001)" cmd /k call "%ROOT_DIR%\scripts\run-agent-api.bat"
start "TalentTrace Assessment Runner (8002)" cmd /k call "%ROOT_DIR%\scripts\run-assessment-runner.bat"
start "TalentTrace Web App (3000)" cmd /k call "%ROOT_DIR%\scripts\run-web.bat"

if "%LAUNCH_MOBILE%"=="1" (
  start "TalentTrace Mobile App (8090)" cmd /k call "%ROOT_DIR%\scripts\run-mobile.bat"
) else (
  echo Done. To also launch the Flutter mobile app, run: scripts\run-mobile.bat
)
