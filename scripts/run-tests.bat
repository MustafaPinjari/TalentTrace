@echo off
setlocal

pushd "%~dp0.." >nul
set "ROOT_DIR=%CD%"
popd >nul

echo === [1/3] Core API checks ^& tests (SQLite test settings) ===
cd /d "%ROOT_DIR%\services\core-api" || exit /b 1
".venv\Scripts\python.exe" manage.py check
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" manage.py check --settings=config.settings_test
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" manage.py spectacular --validate --fail-on-warn --settings=config.settings_test --file "%TEMP%\talenttrace_schema_check.yml"
if errorlevel 1 goto :fail
del /q "%TEMP%\talenttrace_schema_check.yml" >nul 2>&1
".venv\Scripts\python.exe" manage.py test accounts tenants placements audit --settings=config.settings_test -v 2
if errorlevel 1 goto :fail

echo.
echo === [2/3] Agent API tests ===
cd /d "%ROOT_DIR%\services\agent-api" || exit /b 1
".venv\Scripts\python.exe" -m unittest discover -s tests -v
if errorlevel 1 goto :fail

echo.
echo === [3/3] Web App ESLint ===
cd /d "%ROOT_DIR%\apps\web" || exit /b 1
call npm.cmd run lint
if errorlevel 1 goto :fail

echo.
echo [PASS] All automated checks passed.
exit /b 0

:fail
echo.
echo [FAIL] One or more checks failed.
exit /b 1
