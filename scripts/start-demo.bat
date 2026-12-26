@echo off
setlocal

pushd "%~dp0.." >nul
set "ROOT_DIR=%CD%"
popd >nul

echo Launching full TalentTrace workspace (SQLite local mode + auto-seeded demo)...
echo   - Web Workspace: http://localhost:3000
echo   - Core API:      http://localhost:8000/api/docs/
echo   - Agent API:     http://127.0.0.1:8001/docs
echo.

call "%ROOT_DIR%\scripts\start-all.bat" --sqlite
