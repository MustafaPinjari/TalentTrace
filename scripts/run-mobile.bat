@echo off
setlocal

pushd "%~dp0.." >nul
set "MOBILE_DIR=%CD%\apps\mobile"
popd >nul

cd /d "%MOBILE_DIR%" || exit /b 1

set "FLUTTER_BIN=flutter"
where flutter >nul 2>&1
if errorlevel 1 (
  if exist "C:\flutter\bin\flutter.bat" (
    set "FLUTTER_BIN=C:\flutter\bin\flutter.bat"
  ) else (
    echo [ERROR] Flutter CLI not found in PATH or C:\flutter\bin\flutter.bat.
    pause
    exit /b 1
  )
)

echo Fetching Flutter dependencies...
call "%FLUTTER_BIN%" pub get
if errorlevel 1 (
  echo [ERROR] flutter pub get failed.
  pause
  exit /b 1
)

echo Launching Flutter Mobile App...
call "%FLUTTER_BIN%" run
