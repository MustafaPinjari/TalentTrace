@echo off
setlocal

pushd "%~dp0.." >nul
set "WEB_DIR=%CD%\apps\web"
popd >nul

cd /d "%WEB_DIR%" || exit /b 1

if not exist ".env.local" (
  if exist ".env.example" (
    copy ".env.example" ".env.local" >nul
    echo [INFO] Created apps\web\.env.local from .env.example.
  )
)

if not exist "node_modules" (
  echo [INFO] Installing npm dependencies...
  call npm.cmd install
  if errorlevel 1 (
    echo [ERROR] npm install failed.
    pause
    exit /b 1
  )
)

echo Starting Next.js Web App on http://localhost:3000 ...
call npm.cmd run dev
