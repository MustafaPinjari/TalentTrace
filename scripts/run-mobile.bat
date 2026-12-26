@echo off
setlocal

pushd "%~dp0.." >nul
set "ROOT_DIR=%CD%"
set "MOBILE_DIR=%CD%\apps\mobile"
popd >nul

cd /d "%MOBILE_DIR%" || (
  echo [ERROR] Could not enter "%MOBILE_DIR%".
  pause
  exit /b 1
)

set "FLUTTER_BIN="
for /f "delims=" %%F in ('where flutter.bat 2^>nul') do (
  if not defined FLUTTER_BIN set "FLUTTER_BIN=%%~fF"
)
if not defined FLUTTER_BIN (
  if exist "C:\flutter\bin\flutter.bat" set "FLUTTER_BIN=C:\flutter\bin\flutter.bat"
)

set "TARGET_MODE=%~1"
if "%TARGET_MODE%"=="" set "TARGET_MODE=web-bundle"

set "API_DEFINE=--dart-define=CORE_API_URL=http://localhost:8000/api/v1 --dart-define=AGENT_API_URL=http://localhost:8001/api/v1"

if /i "%TARGET_MODE%"=="android" (
  if not defined FLUTTER_BIN (
    echo [ERROR] flutter.bat not found in PATH or C:\flutter\bin\flutter.bat.
    pause
    exit /b 1
  )
  call "%FLUTTER_BIN%" pub get || (pause & exit /b 1)
  call "%FLUTTER_BIN%" run -d android --dart-define=CORE_API_URL=http://10.0.2.2:8000/api/v1 --dart-define=AGENT_API_URL=http://10.0.2.2:8001/api/v1
  pause
  exit /b %errorlevel%
)

if /i "%TARGET_MODE%"=="dev" (
  if not defined FLUTTER_BIN (
    echo [ERROR] flutter.bat not found in PATH or C:\flutter\bin\flutter.bat.
    pause
    exit /b 1
  )
  echo [1/2] Fetching Flutter dependencies using "%FLUTTER_BIN%"...
  call "%FLUTTER_BIN%" pub get || (pause & exit /b 1)
  echo [2/2] Starting Flutter debug dev server ^(http://localhost:8090^)...
  start "TalentTrace Mobile Browser Opener" /min powershell -NoProfile -Command "for ($i=0; $i -lt 90; $i++) { try { $r = Invoke-WebRequest -Uri 'http://localhost:8090/' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200) { Start-Process 'http://localhost:8090/'; exit 0 } } catch { Start-Sleep -Seconds 1 } }"
  call "%FLUTTER_BIN%" run -d web-server --web-port=8090 --web-hostname=localhost %API_DEFINE%
  echo.
  echo [INFO] Flutter Companion dev process exited ^(code %errorlevel%^).
  pause
  exit /b %errorlevel%
)

set "NEED_BUILD=0"
if /i "%TARGET_MODE%"=="rebuild" set "NEED_BUILD=1"
if not exist "%MOBILE_DIR%\build\web\main.dart.js" set "NEED_BUILD=1"

if "%NEED_BUILD%"=="1" (
  if not defined FLUTTER_BIN (
    echo [ERROR] flutter.bat not found in PATH or C:\flutter\bin\flutter.bat.
    pause
    exit /b 1
  )
  echo [1/2] Building compiled Flutter Web bundle using "%FLUTTER_BIN%"...
  call "%FLUTTER_BIN%" pub get
  if errorlevel 1 (
    echo [ERROR] flutter pub get failed.
    pause
    exit /b 1
  )
  call "%FLUTTER_BIN%" build web %API_DEFINE%
  if errorlevel 1 (
    echo [ERROR] flutter build web failed.
    pause
    exit /b 1
  )
) else (
  echo [1/2] Using compiled Flutter bundle at apps\mobile\build\web ^(pass "rebuild" to recompile^).
)

echo [2/2] Starting TalentTrace Companion server on http://localhost:8090/ ...
start "TalentTrace Mobile Browser Opener" /min powershell -NoProfile -Command "for ($i=0; $i -lt 30; $i++) { try { $r = Invoke-WebRequest -Uri 'http://localhost:8090/' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200) { Start-Process 'http://localhost:8090/'; exit 0 } } catch { Start-Sleep -Milliseconds 300 } }"
node "%ROOT_DIR%\scripts\serve-mobile-web.mjs" "%MOBILE_DIR%\build\web" 8090
echo.
echo [INFO] Flutter Companion server exited ^(code %errorlevel%^).
pause
