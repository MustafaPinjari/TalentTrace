param(
    [string]$BackupUser = "",
    [switch]$SchemaOnlyFallback,
    [switch]$KeepDump
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$EnvFile = Join-Path $RepoRoot "services\core-api\.env"
$PgBin = "C:\Program Files\PostgreSQL\16\bin"
$PgDump = Join-Path $PgBin "pg_dump.exe"
$PgRestore = Join-Path $PgBin "pg_restore.exe"
$Psql = Join-Path $PgBin "psql.exe"

if (-not (Test-Path $EnvFile)) {
    throw "Missing services/core-api/.env; cannot read PostgreSQL 16 connection settings."
}
foreach ($bin in @($PgDump, $PgRestore, $Psql)) {
    if (-not (Test-Path $bin)) {
        throw "Required PostgreSQL 16 utility missing: $bin"
    }
}

$cfg = @{}
Get-Content $EnvFile | ForEach-Object {
    $line = $_.Trim()
    if ($line -and -not $line.StartsWith("#") -and $line.Contains("=")) {
        $idx = $line.IndexOf("=")
        $k = $line.Substring(0, $idx).Trim()
        $v = $line.Substring($idx + 1).Trim().Trim('"').Trim("'")
        $cfg[$k] = $v
    }
}

$PgHost = if ($cfg["POSTGRES_HOST"]) { $cfg["POSTGRES_HOST"] } else { "127.0.0.1" }
$PgPort = if ($cfg["POSTGRES_PORT"]) { $cfg["POSTGRES_PORT"] } else { "5432" }
$PgDb = if ($cfg["POSTGRES_DB"]) { $cfg["POSTGRES_DB"] } else { "talenttrace" }
$AppUser = if ($cfg["POSTGRES_USER"]) { $cfg["POSTGRES_USER"] } else { "talenttrace_user" }
$AppPassword = $cfg["POSTGRES_PASSWORD"]

$ResolvedUser = if ($BackupUser) {
    $BackupUser
} elseif ($env:POSTGRES_BACKUP_USER) {
    $env:POSTGRES_BACKUP_USER
} elseif ($cfg["POSTGRES_BACKUP_USER"]) {
    $cfg["POSTGRES_BACKUP_USER"]
} else {
    $AppUser
}

$ResolvedPassword = if ($env:POSTGRES_BACKUP_PASSWORD) {
    $env:POSTGRES_BACKUP_PASSWORD
} elseif ($cfg["POSTGRES_BACKUP_PASSWORD"]) {
    $cfg["POSTGRES_BACKUP_PASSWORD"]
} else {
    $AppPassword
}

if ($PgPort -eq "5433") {
    throw "Safety guard: refusing to target port 5433 (PostgreSQL 19 untouched policy)."
}
if (-not $ResolvedPassword) {
    throw "Backup password unavailable (set POSTGRES_BACKUP_PASSWORD or services/core-api/.env POSTGRES_PASSWORD)."
}

$BackupDir = Join-Path $RepoRoot ".tmp_backups"
New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null
$Stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$DumpPath = Join-Path $BackupDir "talenttrace_pg16_$Stamp.dump"
$TempDb = "talenttrace_dr_verify"

$env:PGPASSWORD = $ResolvedPassword

try {
    $tStart = Get-Date
    $bypassCheck = & $Psql -h $PgHost -p $PgPort -U $ResolvedUser -d $PgDb -t -A -c "SELECT rolbypassrls OR rolsuper FROM pg_roles WHERE rolname = current_user;"
    $canBypassRls = ($bypassCheck | Select-Object -Last 1).Trim() -eq "t"

    if (-not $canBypassRls -and -not $SchemaOnlyFallback) {
        throw "Role '$ResolvedUser' lacks BYPASSRLS required for full pg_dump across 35 FORCE RLS tables. Re-run with a BYPASSRLS/superuser credential (-BackupUser postgres / env:POSTGRES_BACKUP_PASSWORD) or pass -SchemaOnlyFallback for DDL+RLS structure verification."
    }

    if ($canBypassRls) {
        Write-Host "[DR 1/5] Taking full binary pg_dump -Fc of '$PgDb' as '$ResolvedUser'..."
        & $PgDump -h $PgHost -p $PgPort -U $ResolvedUser -Fc -f $DumpPath $PgDb
    } else {
        Write-Host "[DR 1/5] Role '$ResolvedUser' is NOBYPASSRLS -> taking schema+RLS DDL pg_dump (--schema-only) for structural DR verify..."
        & $PgDump -h $PgHost -p $PgPort -U $ResolvedUser -Fc --schema-only -f $DumpPath $PgDb
    }
    if ($LASTEXITCODE -ne 0) { throw "pg_dump failed with exit code $LASTEXITCODE" }

    $dumpBytes = (Get-Item $DumpPath).Length
    if ($dumpBytes -lt 2048) { throw "Backup archive unexpectedly small ($dumpBytes bytes)." }

    Write-Host "[DR 2/5] Recreating disposable verification database '$TempDb'..."
    & $Psql -h $PgHost -p $PgPort -U $ResolvedUser -d postgres -v ON_ERROR_STOP=1 -c "DROP DATABASE IF EXISTS $TempDb;"
    if ($LASTEXITCODE -ne 0) { throw "Drop temp DB failed." }
    & $Psql -h $PgHost -p $PgPort -U $ResolvedUser -d postgres -v ON_ERROR_STOP=1 -c "CREATE DATABASE $TempDb;"
    if ($LASTEXITCODE -ne 0) { throw "Create temp DB failed." }

    Write-Host "[DR 3/5] Restoring archive into '$TempDb'..."
    & $PgRestore -h $PgHost -p $PgPort -U $ResolvedUser -d $TempDb --no-owner $DumpPath
    if ($LASTEXITCODE -ne 0) { throw "pg_restore failed with exit code $LASTEXITCODE" }

    Write-Host "[DR 4/5] Verifying restored schema, FORCE RLS policies, and triggers..."
    $verifySql = @"
SELECT
    (SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relforcerowsecurity) AS force_rls_tables,
    (SELECT count(*) FROM pg_trigger WHERE tgname IN ('trg_audit_event_immutable', 'trg_m2m_competency_evidence_same_tenant')) AS security_triggers,
    (SELECT count(*) FROM pg_proc WHERE proname IN ('talenttrace_current_tenant_id', 'talenttrace_bind_rls_context')) AS rls_functions;
"@
    $verifyOut = & $Psql -h $PgHost -p $PgPort -U $ResolvedUser -d $TempDb -t -A -F "|" -v ON_ERROR_STOP=1 -c $verifySql
    if ($LASTEXITCODE -ne 0) { throw "Verification query failed." }

    $parts = ($verifyOut | Select-Object -Last 1).Trim().Split("|")
    if ($parts.Length -lt 3 -or [int]$parts[0] -lt 25 -or [int]$parts[1] -lt 2 -or [int]$parts[2] -lt 2) {
        throw "Restored database failed structural/RLS assertions: $verifyOut"
    }

    $modeLabel = if ($canBypassRls) { "FULL_DATA_AND_RLS" } else { "SCHEMA_AND_RLS_ONLY (NOBYPASSRLS)" }
    $elapsed = [math]::Round(((Get-Date) - $tStart).TotalSeconds, 2)
    Write-Host "[DR PASS] Mode=$modeLabel | Archive=$dumpBytes bytes | ForceRLS=$($parts[0]) | Triggers=$($parts[1]) | RLSFuncs=$($parts[2]) | Elapsed=${elapsed}s"
}
finally {
    Write-Host "[DR 5/5] Dropping disposable '$TempDb'..."
    & $Psql -h $PgHost -p $PgPort -U $ResolvedUser -d postgres -c "DROP DATABASE IF EXISTS $TempDb;" | Out-Null
    Remove-Item Env:\PGPASSWORD -ErrorAction SilentlyContinue
    if (-not $KeepDump -and (Test-Path $DumpPath)) {
        Remove-Item -Force $DumpPath -ErrorAction SilentlyContinue
        if ((Get-ChildItem $BackupDir -ErrorAction SilentlyContinue | Measure-Object).Count -eq 0) {
            Remove-Item -Force $BackupDir -ErrorAction SilentlyContinue
        }
    }
}
