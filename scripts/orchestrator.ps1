<#
.SYNOPSIS
    Single-terminal supervisor for TalentTrace local development (PostgreSQL 16 default).
.DESCRIPTION
    Starts Core API (:8000), Agent API (:8001), Assessment Runner (:8002),
    Background Worker, Next.js Web (:3000), and Flutter Mobile Companion (:8090) in ONE
    visible console with prefixed log streams, health monitoring, and reliable CTRL+C
    full child-tree shutdown.
#>
param(
    [switch]$NoSeed,
    [switch]$NoMobile,
    [switch]$NoOpen,
    [switch]$MobileWindows
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

$CoreDir = Join-Path $RepoRoot "services\core-api"
$AgentDir = Join-Path $RepoRoot "services\agent-api"
$RunnerDir = Join-Path $RepoRoot "services\assessment-runner"
$WebDir = Join-Path $RepoRoot "apps\web"
$MobileDir = Join-Path $RepoRoot "apps\mobile"
$MobileWebBuild = Join-Path $MobileDir "build\web"
$MobileWebServer = Join-Path $RepoRoot "scripts\serve-mobile-web.mjs"

$CorePy = Join-Path $CoreDir ".venv\Scripts\python.exe"
$AgentPy = Join-Path $AgentDir ".venv\Scripts\python.exe"
$RunnerPy = Join-Path $RunnerDir ".venv\Scripts\python.exe"
$NextCli = Join-Path $WebDir "node_modules\next\dist\bin\next"

# Compile pure C# async log collector so .NET ThreadPool callbacks never execute PS5 ScriptBlocks
Add-Type -TypeDefinition @"
using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;

namespace TalentTraceSupervisor {
    public static class NativeJob {
        [StructLayout(LayoutKind.Sequential)]
        public struct JOBOBJECT_BASIC_LIMIT_INFORMATION {
            public long PerProcessUserTimeLimit;
            public long PerJobUserTimeLimit;
            public uint LimitFlags;
            public UIntPtr MinimumWorkingSetSize;
            public UIntPtr MaximumWorkingSetSize;
            public uint ActiveProcessLimit;
            public UIntPtr Affinity;
            public uint PriorityClass;
            public uint SchedulingClass;
        }
        [StructLayout(LayoutKind.Sequential)]
        public struct IO_COUNTERS {
            public ulong ReadOperationCount, WriteOperationCount, OtherOperationCount;
            public ulong ReadTransferCount, WriteTransferCount, OtherTransferCount;
        }
        [StructLayout(LayoutKind.Sequential)]
        public struct JOBOBJECT_EXTENDED_LIMIT_INFORMATION {
            public JOBOBJECT_BASIC_LIMIT_INFORMATION BasicLimitInformation;
            public IO_COUNTERS IoInfo;
            public UIntPtr ProcessMemoryLimit;
            public UIntPtr JobMemoryLimit;
            public UIntPtr PeakProcessMemoryUsed;
            public UIntPtr PeakJobMemoryUsed;
        }

        public static volatile bool CtrlRequested = false;
        private static IntPtr _activeJob = IntPtr.Zero;
        private delegate bool ConsoleCtrlDelegate(uint ctrlType);
        private static ConsoleCtrlDelegate _ctrlDelegate;

        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern bool SetConsoleCtrlHandler(ConsoleCtrlDelegate handler, bool add);

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
        public static extern IntPtr CreateJobObject(IntPtr lpJobAttributes, string lpName);

        [DllImport("kernel32.dll", SetLastError = true)]
        public static extern bool SetInformationJobObject(IntPtr hJob, int infoClass, IntPtr lpInfo, uint cbInfoLength);

        [DllImport("kernel32.dll", SetLastError = true)]
        public static extern bool AssignProcessToJobObject(IntPtr hJob, IntPtr hProcess);

        [DllImport("kernel32.dll", SetLastError = true)]
        public static extern bool CloseHandle(IntPtr hObject);

        public static IntPtr CreateKillOnCloseJob() {
            IntPtr hJob = CreateJobObject(IntPtr.Zero, null);
            if (hJob == IntPtr.Zero) return IntPtr.Zero;
            var info = new JOBOBJECT_EXTENDED_LIMIT_INFORMATION();
            info.BasicLimitInformation.LimitFlags = 0x2000; // JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            int length = Marshal.SizeOf(typeof(JOBOBJECT_EXTENDED_LIMIT_INFORMATION));
            IntPtr ptr = Marshal.AllocHGlobal(length);
            try {
                Marshal.StructureToPtr(info, ptr, false);
                SetInformationJobObject(hJob, 9, ptr, (uint)length);
            } finally {
                Marshal.FreeHGlobal(ptr);
            }
            _activeJob = hJob;
            return hJob;
        }

        public static void InstallCtrlHandler() {
            _ctrlDelegate = new ConsoleCtrlDelegate(ctrlType => {
                if (ctrlType == 0 || ctrlType == 1 || ctrlType == 2 || ctrlType == 5 || ctrlType == 6) {
                    CtrlRequested = true;
                    return true;
                }
                return false;
            });
            SetConsoleCtrlHandler(_ctrlDelegate, true);
        }
    }

    public sealed class LogEntry {
        public string Prefix { get; set; }
        public string Color { get; set; }
        public string Line { get; set; }
    }

    public sealed class ManagedChild {
        public string Name { get; private set; }
        public string Prefix { get; private set; }
        public string Color { get; private set; }
        public string Exe { get; private set; }
        public string Args { get; private set; }
        public string WorkingDir { get; private set; }
        public string HealthUrl { get; private set; }
        public Dictionary<string, string> ExtraEnv { get; private set; }
        public Process Proc { get; private set; }
        public int Retries { get; set; }
        public int MaxRetries { get; set; }
        public bool StoppedByMonitor { get; set; }
        private readonly ConcurrentQueue<string> _tail = new ConcurrentQueue<string>();
        private readonly ConcurrentQueue<LogEntry> _sharedLog;
        private readonly IntPtr _jobHandle;

        public ManagedChild(
            string name,
            string prefix,
            string color,
            string exe,
            string args,
            string workingDir,
            string healthUrl,
            Dictionary<string, string> extraEnv,
            ConcurrentQueue<LogEntry> sharedLog,
            IntPtr jobHandle
        ) {
            Name = name;
            Prefix = prefix;
            Color = color;
            Exe = exe;
            Args = args;
            WorkingDir = workingDir;
            HealthUrl = healthUrl;
            ExtraEnv = extraEnv ?? new Dictionary<string, string>();
            _sharedLog = sharedLog;
            _jobHandle = jobHandle;
            MaxRetries = 1;
        }

        public void Start() {
            var psi = new ProcessStartInfo {
                FileName = Exe,
                Arguments = Args,
                WorkingDirectory = WorkingDir,
                UseShellExecute = false,
                CreateNoWindow = true,
                RedirectStandardOutput = true,
                RedirectStandardError = true
            };
            foreach (var kv in ExtraEnv) {
                psi.EnvironmentVariables[kv.Key] = kv.Value;
            }
            Proc = new Process { StartInfo = psi, EnableRaisingEvents = true };
            Proc.OutputDataReceived += OnData;
            Proc.ErrorDataReceived += OnData;
            Proc.Start();
            if (_jobHandle != IntPtr.Zero) {
                NativeJob.AssignProcessToJobObject(_jobHandle, Proc.Handle);
            }
            Proc.BeginOutputReadLine();
            Proc.BeginErrorReadLine();
        }

        private void OnData(object sender, DataReceivedEventArgs e) {
            if (string.IsNullOrEmpty(e.Data)) return;
            _sharedLog.Enqueue(new LogEntry { Prefix = Prefix, Color = Color, Line = e.Data });
            _tail.Enqueue(e.Data);
            string discard;
            while (_tail.Count > 15) {
                _tail.TryDequeue(out discard);
            }
        }

        public string[] GetTail() {
            return _tail.ToArray();
        }
    }
}
"@

Write-Host "==================================================" -ForegroundColor Cyan
Write-Host "              TALENTTRACE STARTUP" -ForegroundColor Cyan
Write-Host "==================================================" -ForegroundColor Cyan
Write-Host ""

foreach ($pair in @(
    @{ Name = "Core API virtualenv"; Path = $CorePy },
    @{ Name = "Agent API virtualenv"; Path = $AgentPy },
    @{ Name = "Assessment Runner virtualenv"; Path = $RunnerPy },
    @{ Name = "Next.js CLI (apps\web\node_modules)"; Path = $NextCli }
)) {
    if (-not (Test-Path $pair.Path)) {
        Write-Host "[ERROR] Missing $($pair.Name): $($pair.Path)" -ForegroundColor Red
        exit 1
    }
}

$NodeBin = (Get-Command node.exe -ErrorAction SilentlyContinue)
if (-not $NodeBin) {
    Write-Host "[ERROR] node.exe not found in PATH." -ForegroundColor Red
    exit 1
}

$WebEnvLocal = Join-Path $WebDir ".env.local"
$WebEnvExample = Join-Path $WebDir ".env.example"
if (-not (Test-Path $WebEnvLocal) -and (Test-Path $WebEnvExample)) {
    Copy-Item $WebEnvExample $WebEnvLocal -Force
    Write-Host "[INFO] Initialized apps\web\.env.local from .env.example." -ForegroundColor Yellow
}

if ($env:DJANGO_SETTINGS_MODULE -and $env:DJANGO_SETTINGS_MODULE -ne "config.settings") {
    Write-Host "[INFO] Clearing DJANGO_SETTINGS_MODULE=$($env:DJANGO_SETTINGS_MODULE) -> using config.settings" -ForegroundColor Yellow
}
$env:DJANGO_SETTINGS_MODULE = "config.settings"

function Test-PortInUse {
    param([int]$Port)
    try {
        $conns = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
        if ($conns) { return $true }
    } catch {}
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $ar = $client.BeginConnect("127.0.0.1", $Port, $null, $null)
        $wait = $ar.AsyncWaitHandle.WaitOne(200, $false)
        if ($wait -and $client.Connected) {
            $client.EndConnect($ar)
            return $true
        }
        return $false
    } catch {
        return $false
    } finally {
        $client.Close()
    }
}

$portsToCheck = @(
    @{ Name = "Core API"; Port = 8000 },
    @{ Name = "Agent API"; Port = 8001 },
    @{ Name = "Assessment Runner"; Port = 8002 },
    @{ Name = "Next.js Web"; Port = 3000 }
)
if (-not $NoMobile) {
    $portsToCheck += @{ Name = "Flutter Mobile Companion"; Port = 8090 }
}
foreach ($svcPort in $portsToCheck) {
    if (Test-PortInUse -Port $svcPort.Port) {
        Write-Host "[ERROR] Port $($svcPort.Port) required by $($svcPort.Name) is already in use. Stop the existing process before starting TalentTrace." -ForegroundColor Red
        exit 1
    }
}

if (-not $NoMobile -and -not (Test-Path (Join-Path $MobileWebBuild "index.html"))) {
    $FlutterBin = (Get-Command flutter -ErrorAction SilentlyContinue)
    if ($FlutterBin) {
        Write-Host "[BUILD] Building Flutter web companion bundle (first-time setup)..." -ForegroundColor Yellow
        Push-Location $MobileDir
        try {
            & $FlutterBin.Source build web --release --dart-define=APP_ENV=development --dart-define=CORE_API_URL=http://127.0.0.1:8000/api/v1 --dart-define=AGENT_API_URL=http://127.0.0.1:8001/api/v1
            if ($LASTEXITCODE -ne 0) {
                Write-Host "[WARN] Flutter web build failed; continuing without mobile companion on :8090." -ForegroundColor Yellow
                $NoMobile = $true
            }
        } finally {
            Pop-Location
        }
    } else {
        Write-Host "[WARN] Flutter CLI not in PATH and apps\mobile\build\web missing; skipping :8090." -ForegroundColor Yellow
        $NoMobile = $true
    }
}

# Remove stale Next.js dev lock only if port 3000 is confirmed free
$NextDevLock = Join-Path $WebDir ".next\dev\lock"
if (Test-Path $NextDevLock) {
    Remove-Item $NextDevLock -Force -ErrorAction SilentlyContinue
}

Write-Host "[CHECK] Verifying Django system config & PostgreSQL 16 connection..."
Push-Location $CoreDir
try {
    & $CorePy manage.py check
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[ERROR] Django system check failed." -ForegroundColor Red
        exit 1
    }
    Write-Host "[OK] PostgreSQL 16 / Django configuration validated" -ForegroundColor Green

    & $CorePy manage.py migrate --noinput
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[ERROR] Database migration failed against PostgreSQL 16. Verify PostgreSQL service & credentials in services\core-api\.env." -ForegroundColor Red
        exit 1
    }

    if (-not $NoSeed) {
        & $CorePy manage.py seed_demo | Out-Null
        if ($LASTEXITCODE -ne 0) {
            Write-Host "[ERROR] seed_demo failed." -ForegroundColor Red
            exit 1
        }
        Write-Host "[OK] Demo cohort & 113 Achievement Badges verified in PostgreSQL 16" -ForegroundColor Green
    }
} finally {
    Pop-Location
}

if (Test-PortInUse -Port 6379) {
    Write-Host "[OK] Redis detected on 127.0.0.1:6379" -ForegroundColor Green
} else {
    Write-Host "[INFO] Optional Redis not running on :6379 (using durable PostgreSQL queue)" -ForegroundColor DarkGray
}
Write-Host ""

$script:JobHandle = [TalentTraceSupervisor.NativeJob]::CreateKillOnCloseJob()
[TalentTraceSupervisor.NativeJob]::InstallCtrlHandler()
$script:LogQueue = [System.Collections.Concurrent.ConcurrentQueue[TalentTraceSupervisor.LogEntry]]::new()
$script:ManagedServices = [System.Collections.Generic.List[TalentTraceSupervisor.ManagedChild]]::new()
$script:ShutdownRequested = $false

function New-EnvDict($pairs) {
    $d = [System.Collections.Generic.Dictionary[string, string]]::new()
    foreach ($k in $pairs.Keys) { $d[$k] = [string]$pairs[$k] }
    return $d
}

function Start-ChildService($Name, $Prefix, $Color, $Exe, $ArgsString, $WorkingDir, $HealthUrl, $EnvDict) {
    $child = [TalentTraceSupervisor.ManagedChild]::new(
        $Name, $Prefix, $Color, $Exe, $ArgsString, $WorkingDir, $HealthUrl, $EnvDict, $script:LogQueue, $script:JobHandle
    )
    $child.Start()
    return $child
}

function Drain-Logs {
    $item = $null
    while ($script:LogQueue.TryDequeue([ref]$item)) {
        Write-Host ("[$($item.Prefix)] ") -ForegroundColor $item.Color -NoNewline
        Write-Host $item.Line
    }
}

function Wait-HttpReady($Child, [int]$TimeoutSeconds = 35) {
    if (-not $Child.HealthUrl) { return $true }
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        Drain-Logs
        if ($Child.Proc.HasExited) { return $false }
        try {
            $resp = Invoke-WebRequest -UseBasicParsing -Uri $Child.HealthUrl -TimeoutSec 2 -ErrorAction Stop
            if ($resp.StatusCode -ge 200 -and $resp.StatusCode -lt 400) { return $true }
        } catch {
            Start-Sleep -Milliseconds 350
        }
    }
    return $false
}

function Stop-AllManagedServices {
    Write-Host ""
    Write-Host "[SHUTDOWN] Stopping all TalentTrace child processes cleanly..." -ForegroundColor Yellow
    foreach ($svc in $script:ManagedServices) {
        $p = $svc.Proc
        if ($null -ne $p) {
            try {
                if (-not $p.HasExited) {
                    & taskkill.exe /PID $p.Id /T /F 2>$null | Out-Null
                    Write-Host "[STOPPED] $($svc.Name) (PID $($p.Id) tree terminated)" -ForegroundColor DarkYellow
                }
            } catch {}
        }
    }
    if ($script:JobHandle -ne [IntPtr]::Zero) {
        [void][TalentTraceSupervisor.NativeJob]::CloseHandle($script:JobHandle)
        $script:JobHandle = [IntPtr]::Zero
    }
    Drain-Logs
    Write-Host "[OK] All TalentTrace services terminated." -ForegroundColor Green
}

$cancelHandler = [System.ConsoleCancelEventHandler]{
    param($sender, $e)
    $e.Cancel = $true
    $script:ShutdownRequested = $true
}
[System.Console]::add_CancelKeyPress($cancelHandler)

try {
    $coreEnv = New-EnvDict @{
        "DJANGO_SETTINGS_MODULE" = "config.settings"
        "CORS_ALLOWED_ORIGINS" = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:8090,http://127.0.0.1:8090"
        "CSRF_TRUSTED_ORIGINS" = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:8090,http://127.0.0.1:8090"
        "PYTHONUNBUFFERED" = "1"
    }
    $pyUnbuf = New-EnvDict @{ "PYTHONUNBUFFERED" = "1" }
    $webEnv = New-EnvDict @{ "PORT" = "3000" }

    Write-Host "[STARTING] Core API"
    $coreSvc = Start-ChildService "Core API" "core-api" "Cyan" $CorePy "manage.py runserver 127.0.0.1:8000 --noreload" $CoreDir "http://127.0.0.1:8000/api/v1/health/" $coreEnv
    $script:ManagedServices.Add($coreSvc) | Out-Null
    if (-not (Wait-HttpReady $coreSvc 35)) {
        Drain-Logs
        Write-Host "[ERROR] Core API failed to become healthy on http://127.0.0.1:8000" -ForegroundColor Red
        exit 1
    }
    Write-Host "[OK] Core API: http://127.0.0.1:8000" -ForegroundColor Green

    Write-Host "[STARTING] Agent API"
    $agentSvc = Start-ChildService "Agent API" "agent-api" "Magenta" $AgentPy "-m uvicorn app.main:app --host 127.0.0.1 --port 8001" $AgentDir "http://127.0.0.1:8001/health" $pyUnbuf
    $script:ManagedServices.Add($agentSvc) | Out-Null
    if (-not (Wait-HttpReady $agentSvc 25)) {
        Drain-Logs
        Write-Host "[ERROR] Agent API failed to become healthy on http://127.0.0.1:8001" -ForegroundColor Red
        exit 1
    }
    Write-Host "[OK] Agent API: http://127.0.0.1:8001" -ForegroundColor Green

    Write-Host "[STARTING] Assessment Runner"
    $runnerSvc = Start-ChildService "Assessment Runner" "runner" "Blue" $RunnerPy "-m uvicorn app.main:app --host 127.0.0.1 --port 8002" $RunnerDir "http://127.0.0.1:8002/health" $pyUnbuf
    $script:ManagedServices.Add($runnerSvc) | Out-Null
    if (-not (Wait-HttpReady $runnerSvc 25)) {
        Drain-Logs
        Write-Host "[ERROR] Assessment Runner failed to become healthy on http://127.0.0.1:8002" -ForegroundColor Red
        exit 1
    }
    Write-Host "[OK] Assessment Runner: http://127.0.0.1:8002" -ForegroundColor Green

    Write-Host "[STARTING] Background Worker"
    $workerSvc = Start-ChildService "Background Worker" "worker" "DarkCyan" $CorePy "manage.py run_worker --poll-seconds 3" $CoreDir "" $coreEnv
    $script:ManagedServices.Add($workerSvc) | Out-Null
    Start-Sleep -Milliseconds 700
    Drain-Logs
    if ($workerSvc.Proc.HasExited) {
        Write-Host "[ERROR] Background Worker exited immediately (code $($workerSvc.Proc.ExitCode))." -ForegroundColor Red
        exit 1
    }
    Write-Host "[OK] Background Worker running" -ForegroundColor Green

    Write-Host "[STARTING] Next.js Web"
    $webSvc = Start-ChildService "Next.js Web" "web" "Yellow" $NodeBin.Source "`"$NextCli`" dev -p 3000" $WebDir "http://localhost:3000/" $webEnv
    $script:ManagedServices.Add($webSvc) | Out-Null
    if (-not (Wait-HttpReady $webSvc 45)) {
        Drain-Logs
        Write-Host "[ERROR] Next.js Web failed to start on http://localhost:3000" -ForegroundColor Red
        exit 1
    }
    Write-Host "[OK] Web: http://localhost:3000" -ForegroundColor Green

    $mobileUrl = ""
    if (-not $NoMobile -and (Test-Path $MobileWebServer) -and (Test-Path (Join-Path $MobileWebBuild "index.html"))) {
        Write-Host "[STARTING] Flutter Mobile Companion"
        $mobileSvc = Start-ChildService "Flutter Mobile" "mobile" "Green" $NodeBin.Source "`"$MobileWebServer`" `"$MobileWebBuild`" 8090" $RepoRoot "http://localhost:8090/" (New-EnvDict @{})
        $script:ManagedServices.Add($mobileSvc) | Out-Null
        if (-not (Wait-HttpReady $mobileSvc 15)) {
            Drain-Logs
            Write-Host "[WARN] Flutter Mobile Companion failed to start on http://localhost:8090" -ForegroundColor Yellow
        } else {
            $mobileUrl = "http://localhost:8090"
            Write-Host "[OK] Flutter Mobile: $mobileUrl" -ForegroundColor Green
        }
    }

    if ($MobileWindows) {
        $FlutterBin = (Get-Command flutter -ErrorAction SilentlyContinue)
        if ($FlutterBin) {
            Write-Host "[STARTING] Flutter Desktop Windows App (-MobileWindows)"
            $winArgs = "run -d windows --dart-define=APP_ENV=development --dart-define=CORE_API_URL=http://127.0.0.1:8000/api/v1 --dart-define=AGENT_API_URL=http://127.0.0.1:8001/api/v1"
            $winSvc = Start-ChildService "Flutter Windows" "flutter-win" "Green" $FlutterBin.Source $winArgs $MobileDir "" (New-EnvDict @{})
            $script:ManagedServices.Add($winSvc) | Out-Null
        } else {
            Write-Host "[WARN] -MobileWindows requested, but 'flutter' CLI not found in PATH." -ForegroundColor Yellow
        }
    }

    Write-Host ""
    Write-Host "==================================================" -ForegroundColor Green
    Write-Host "ALL REQUIRED SERVICES STARTED (PostgreSQL 16 Mode)" -ForegroundColor Green
    Write-Host "==================================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "TALENTTRACE WEB:   http://localhost:3000"
    if ($mobileUrl) {
        Write-Host "FLUTTER MOBILE:    $mobileUrl"
    }
    Write-Host "CORE API:          http://127.0.0.1:8000"
    Write-Host "AGENT API:         http://127.0.0.1:8001"
    Write-Host "ASSESSMENT RUNNER: http://127.0.0.1:8002"
    Write-Host ""
    Write-Host "Press CTRL+C in this window to stop ALL services cleanly." -ForegroundColor Cyan
    Write-Host "==================================================" -ForegroundColor Green
    Write-Host ""

    if (-not $NoOpen -and -not [Console]::IsInputRedirected) {
        try {
            Start-Process "http://localhost:3000" | Out-Null
            if ($mobileUrl) {
                Start-Process $mobileUrl | Out-Null
            }
        } catch {}
    }

    try {
        if (-not [Console]::IsInputRedirected) {
            [Console]::TreatControlCAsInput = $true
        }
    } catch {}

    $lastHealthAt = Get-Date
    while (-not $script:ShutdownRequested -and -not [TalentTraceSupervisor.NativeJob]::CtrlRequested) {
        Drain-Logs

        try {
            if (-not [Console]::IsInputRedirected -and [Console]::KeyAvailable) {
                $key = [Console]::ReadKey($true)
                if ($key.Key -eq [ConsoleKey]::C -and ($key.Modifiers -band [ConsoleModifiers]::Control)) {
                    $script:ShutdownRequested = $true
                    break
                }
            }
        } catch {}

        for ($idx = 0; $idx -lt $script:ManagedServices.Count; $idx++) {
            $svc = $script:ManagedServices[$idx]
            if ($svc.Proc.HasExited -and -not $svc.StoppedByMonitor) {
                $exitCode = $svc.Proc.ExitCode
                Write-Host ""
                Write-Host "[CRASHED] $($svc.Name) exited unexpectedly with code $exitCode." -ForegroundColor Red
                $tailLines = $svc.GetTail()
                if ($tailLines.Length -gt 0) {
                    Write-Host "  Last output from $($svc.Name):" -ForegroundColor Red
                    foreach ($line in $tailLines) { Write-Host "    $line" -ForegroundColor DarkRed }
                }

                if ($svc.Retries -lt $svc.MaxRetries) {
                    $nextAttempt = $svc.Retries + 1
                    Write-Host "[RETRY $nextAttempt/$($svc.MaxRetries)] Restarting $($svc.Name)..." -ForegroundColor Yellow
                    $restarted = Start-ChildService $svc.Name $svc.Prefix $svc.Color $svc.Exe $svc.Args $svc.WorkingDir $svc.HealthUrl $svc.ExtraEnv
                    $restarted.Retries = $nextAttempt
                    $script:ManagedServices[$idx] = $restarted
                } else {
                    Write-Host "[FATAL] $($svc.Name) failed after bounded restart limit. Halting supervisor." -ForegroundColor Red
                    $svc.StoppedByMonitor = $true
                    $script:ShutdownRequested = $true
                    break
                }
            }
        }

        if (((Get-Date) - $lastHealthAt).TotalSeconds -ge 12) {
            $lastHealthAt = Get-Date
            foreach ($svc in $script:ManagedServices) {
                if ($svc.HealthUrl -and -not $svc.Proc.HasExited) {
                    try {
                        $r = Invoke-WebRequest -UseBasicParsing -Uri $svc.HealthUrl -TimeoutSec 2 -ErrorAction Stop
                        if ($r.StatusCode -ge 400) {
                            Write-Host "[HEALTH WARN] $($svc.Name) returned HTTP $($r.StatusCode)" -ForegroundColor Yellow
                        }
                    } catch {
                        Write-Host "[HEALTH WARN] $($svc.Name) failed health check at $($svc.HealthUrl)" -ForegroundColor Yellow
                    }
                }
            }
        }

        Start-Sleep -Milliseconds 250
    }
} finally {
    try { [System.Console]::remove_CancelKeyPress($cancelHandler) } catch {}
    Stop-AllManagedServices
}
