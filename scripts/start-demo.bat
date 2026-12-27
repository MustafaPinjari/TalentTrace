@echo off
setlocal

pushd "%~dp0.." >nul
set "ROOT_DIR=%CD%"
popd >nul

echo Launching full TalentTrace demo workspace ^(SQLite local mode + auto-seeded demo + Flutter Companion^)...
echo   - Web Workspace:     http://localhost:3000
echo   - Core API:          http://127.0.0.1:8000/api/docs/
echo   - Agent API:         http://127.0.0.1:8001/docs
echo   - Assessment Runner: http://127.0.0.1:8002/health
echo   - Companion App:     http://localhost:8090
echo.

call "%ROOT_DIR%\scripts\start-all.bat" --sqlite --with-mobile
