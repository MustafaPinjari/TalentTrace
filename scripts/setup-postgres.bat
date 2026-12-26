@echo off
setlocal enabledelayedexpansion

echo ============================================================================
echo TalentTrace PostgreSQL Role & Database Setup
echo ============================================================================
echo This script prompts for your postgres superuser password interactively and
echo creates/updates the local 'talenttrace' role + 'talenttrace_dev' database
echo matching services\core-api\.env without hardcoding secrets.
echo.

set "PG_PORT=5433"
set "PG_USER=talenttrace"
set "PG_DB=talenttrace_dev"
set "PG_PASS="

if exist "services\core-api\.env" (
  for /f "usebackq tokens=1,* delims==" %%A in ("services\core-api\.env") do (
    if /I "%%A"=="POSTGRES_PORT" set "PG_PORT=%%B"
    if /I "%%A"=="POSTGRES_USER" set "PG_USER=%%B"
    if /I "%%A"=="POSTGRES_DB" set "PG_DB=%%B"
    if /I "%%A"=="POSTGRES_PASSWORD" set "PG_PASS=%%B"
  )
)

set "PSQL_BIN=C:\Program Files\PostgreSQL\16\bin\psql.exe"
if not exist "!PSQL_BIN!" (
  set "PSQL_BIN=C:\Program Files\PostgreSQL\19\bin\psql.exe"
)

if not exist "!PSQL_BIN!" (
  echo [ERROR] psql.exe not found under C:\Program Files\PostgreSQL\{16,19}\bin.
  exit /b 1
)

if "!PG_PASS!"=="" (
  echo [ERROR] POSTGRES_PASSWORD is empty in services\core-api\.env.
  exit /b 1
)

echo Using psql: !PSQL_BIN! on localhost:!PG_PORT!
echo When prompted, enter the password for PostgreSQL superuser 'postgres'.
"!PSQL_BIN!" -U postgres -h localhost -p !PG_PORT! -v db_password="!PG_PASS!" -f "scripts\setup-postgres.sql"
if errorlevel 1 (
  echo [ERROR] PostgreSQL setup failed. Verify port !PG_PORT! and 'postgres' password.
  exit /b 1
)

echo [OK] Provisioned role '!PG_USER!' and database '!PG_DB!'.
echo Next: run services\core-api\.venv\Scripts\python.exe services\core-api\manage.py migrate
