# The PowerShell launcher against a real wslc on Windows (platform/launcher, LCH-016 to LCH-018,
# design D3 of launcher-windows-wslc). CI has no WSL 3, so a maintainer runs this once per change to
# the twin, on Windows with WSL 3.0.5 or later, and records the result on the change's issue.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\launcher-e2e.ps1 [-Channel next]
#
# Uses the published releases.json and images of the chosen channel. Everything has a throwaway name
# (instance autodo-e2e-<pid>, its own settings folder and launcher folder) and is removed at the end;
# it never touches the instance `autodo` or anything it didn't create. No data, synthetic or real.
param([string]$Channel = 'next', [int]$Port = 18446)
Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'

$here = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$launcher = Join-Path $here 'launcher\autodo.ps1'
$instance = "autodo-e2e-$PID"
$work = Join-Path ([IO.Path]::GetTempPath()) $instance
New-Item -ItemType Directory -Force -Path $work | Out-Null
$env:AUTODO_INSTANCE = $instance
$env:APPDATA = Join-Path $work 'AppData'
$env:AUTODO_BIN_DIR = Join-Path $work 'bin'
$env:AUTODO_TTY = Join-Path $work 'tty'
$failures = 0

function Step([string]$Name, [string[]]$Arguments, [int]$Want = 0) {
    Write-Host "== $Name"
    & powershell -NoProfile -ExecutionPolicy Bypass -File $launcher @Arguments
    if ($LASTEXITCODE -ne $Want) {
        Write-Host "FAIL: $Name exited $LASTEXITCODE, wanted $Want" -ForegroundColor Red
        $script:failures++
    }
}

try {
    Step 'install' @('install', '--channel', $Channel, '--port', "$Port")
    Step 'status' @('status')
    $response = $null
    try {
        # The instance's own CA isn't trusted here; any TLS answer proves the publish works.
        [Net.ServicePointManager]::ServerCertificateValidationCallback = { $true }
        # Windows PowerShell 5.1 offers only SSL3/TLS 1.0 by default; the instance needs TLS 1.2 or later.
        $protocols = [Net.SecurityProtocolType]::Tls12
        if ([enum]::GetNames([Net.SecurityProtocolType]) -contains 'Tls13') {
            $protocols = $protocols -bor [Net.SecurityProtocolType]::Tls13
        }
        [Net.ServicePointManager]::SecurityProtocol = $protocols
        $response = Invoke-WebRequest -UseBasicParsing -Uri "https://localhost:$Port/healthz" -TimeoutSec 10
    } catch {
        Write-Host "FAIL: https://localhost:$Port/healthz did not answer: $_" -ForegroundColor Red
        $failures++
    }
    if ($response) { Write-Host "healthz: $($response.StatusCode)" }
    Step 'stop' @('stop')
    Step 'start' @('start')
    Step 'upgrade --check' @('upgrade', '--check')
    Set-Content -Path $env:AUTODO_TTY -Value $instance
    Step 'uninstall --purge' @('uninstall', '--purge')
} finally {
    # Whatever is left, if a step failed half-way.
    & wslc remove -f $instance 2>$null | Out-Null
    foreach ($volume in @(& wslc volume ls --filter "label=now.autodo.launcher=$instance" -q 2>$null)) {
        if ($volume) { & wslc volume rm $volume 2>$null | Out-Null }
    }
    Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue
}

if ($failures -gt 0) {
    Write-Host "$failures step(s) failed" -ForegroundColor Red
    exit 1
}
Write-Host 'launcher-e2e.ps1: every step passed' -ForegroundColor Green
