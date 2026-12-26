-- Idempotent local PostgreSQL role & database initialization for TalentTrace.
-- Run as PostgreSQL superuser (e.g., postgres) via scripts\setup-postgres.bat.
-- Replace :'db_password' only via psql variable (-v db_password=...).

SELECT format(
  'CREATE ROLE talenttrace WITH LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE;',
  :'db_password'
)
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'talenttrace')
\gexec

SELECT format(
  'ALTER ROLE talenttrace WITH LOGIN PASSWORD %L;',
  :'db_password'
)
WHERE EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'talenttrace')
\gexec

SELECT 'CREATE DATABASE talenttrace_dev OWNER talenttrace ENCODING ''UTF8'';'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'talenttrace_dev')
\gexec

ALTER DATABASE talenttrace_dev OWNER TO talenttrace;
GRANT ALL PRIVILEGES ON DATABASE talenttrace_dev TO talenttrace;
