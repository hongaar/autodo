# autodo installer for Windows (capability platform/launcher, LCH-015). https://autodo.now/install/#windows
#
#   irm https://autodo.now/install.ps1 | iex
#   & ([scriptblock]::Create((irm https://autodo.now/install.ps1))) --channel next --port 8443 --lan
#
# Needs WSL 3.0.5 or later with WSL containers (wslc); no Docker Desktop and no administrator
# rights. Downloads the `autodo.ps1` launcher, verifies it against SHA256SUMS, installs it in
# %LOCALAPPDATA%\autodo\bin\launcher with an `autodo.cmd` shim in %LOCALAPPDATA%\autodo\bin, adds that
# folder to your user PATH, and runs `autodo install` with these arguments (or, when autodo is already
# installed, only updates the launcher). It installs nothing else on this computer.
#
# Only the shim is on PATH: PowerShell runs a `.ps1` before a `.cmd` of the same name, and the default
# execution policy (Restricted) refuses the `.ps1`. The shim runs it with `-ExecutionPolicy Bypass`.
#
# `irm | iex` runs this as a script block in the user's own session, where `exit` would end the session
# and close the window (LCH-021). So the steps run in a child scope, which keeps their settings and
# variables out of the session, and stop with `return`, leaving the exit code in $LASTEXITCODE. Only a
# run as a script file exits with it.
#
# Written for Windows PowerShell 5.1: no PowerShell 7 syntax.
& {
    Set-StrictMode -Version 2.0
    $ErrorActionPreference = 'Stop'

    function Get-Env([string]$Name, [string]$Default) {
        $value = [Environment]::GetEnvironmentVariable($Name)
        if ([string]::IsNullOrEmpty($value)) { return $Default }
        return $value
    }

    $OnWindows = ($PSVersionTable.PSEdition -eq 'Desktop') -or ((Test-Path variable:IsWindows) -and $IsWindows)
    $Site = Get-Env 'AUTODO_SITE' 'https://autodo.now'
    $LocalAppData = Get-Env 'LOCALAPPDATA' ([Environment]::GetFolderPath('LocalApplicationData'))
    $AppData = Get-Env 'APPDATA' ([Environment]::GetFolderPath('ApplicationData'))
    $Instance = Get-Env 'AUTODO_INSTANCE' 'autodo'
    $BinDir = Get-Env 'AUTODO_BIN_DIR' (Join-Path (Join-Path $LocalAppData 'autodo') 'bin')
    $LauncherDir = Join-Path $BinDir 'launcher'
    $Settings = Join-Path (Join-Path $AppData 'autodo') "$Instance.env"
    $InstallPage = 'https://autodo.now/install/#windows'
    $Work = $null

    function Stop-Installer([string]$Text) {
        [Console]::Error.WriteLine("autodo installer: $Text")
        if ($Work -and (Test-Path -LiteralPath $Work)) {
            Remove-Item -LiteralPath $Work -Recurse -Force -ErrorAction SilentlyContinue
        }
        $global:LASTEXITCODE = 1
    }

    function Get-Download([string]$Name, [string]$Destination) {
        if (Test-Path -LiteralPath $Site -PathType Container) {
            $source = Join-Path $Site $Name
            if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { return $false }
            Copy-Item -LiteralPath $source -Destination $Destination -Force
            return $true
        }
        try {
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            Invoke-WebRequest -UseBasicParsing -Uri "$Site/$Name" -OutFile $Destination
            return $true
        } catch {
            return $false
        }
    }

    # 1. WSL containers.
    $wslc = Get-Command wslc -ErrorAction SilentlyContinue
    $answers = $false
    if ($wslc) {
        $ErrorActionPreference = 'Continue'
        $null = & wslc version 2>$null
        $ErrorActionPreference = 'Stop'
        $answers = ($LASTEXITCODE -eq 0)
    }
    if (-not $answers) {
        Stop-Installer "autodo on Windows needs WSL 3.0.5 or later with WSL containers (wslc). Install or update WSL first (``wsl --update``), then try again: $InstallPage"
        return
    }

    # 2. The launcher, checked against SHA256SUMS.
    $Work = Join-Path ([IO.Path]::GetTempPath()) ("autodo-install-" + [Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $Work | Out-Null
    $launcher = Join-Path $Work 'autodo.ps1'
    $sums = Join-Path $Work 'SHA256SUMS'
    if (-not (Get-Download 'autodo.ps1' $launcher)) { Stop-Installer "could not download the launcher from $Site"; return }
    if (-not (Get-Download 'SHA256SUMS' $sums)) { Stop-Installer "could not download SHA256SUMS from $Site"; return }
    $want = ''
    foreach ($line in [IO.File]::ReadAllLines($sums)) {
        $parts = $line -split '\s+', 2
        if ($parts.Count -eq 2 -and ($parts[1] -ceq 'autodo.ps1' -or $parts[1] -ceq '*autodo.ps1')) { $want = $parts[0] }
    }
    $sha = [Security.Cryptography.SHA256]::Create()
    $stream = [IO.File]::OpenRead($launcher)
    try { $bytes = $sha.ComputeHash($stream) } finally { $stream.Dispose(); $sha.Dispose() }
    $have = (($bytes | ForEach-Object { $_.ToString('x2') }) -join '')
    if (-not $want -or $have -ne $want.ToLowerInvariant()) {
        Stop-Installer 'the downloaded launcher did not match its checksum in SHA256SUMS; nothing was installed'
        return
    }

    # 3. Install it one folder below PATH, with a shim that runs it whatever the execution policy. The
    #    shim's `goto` to a missing label ends the batch file at once (as npm's shims do), so cmd.exe never
    #    reads it again, which `autodo uninstall` deletes; the command after `||` still runs, and its exit
    #    code is the shim's.
    New-Item -ItemType Directory -Force -Path $LauncherDir | Out-Null
    $staged = Join-Path $LauncherDir ".autodo.new.$PID.ps1"
    Copy-Item -LiteralPath $launcher -Destination $staged -Force
    Move-Item -LiteralPath $staged -Destination (Join-Path $LauncherDir 'autodo.ps1') -Force
    $shim = "@goto #_undefined_# 2>NUL || powershell -NoProfile -ExecutionPolicy Bypass -File ""%~dp0launcher\autodo.ps1"" %*`r`n"
    [IO.File]::WriteAllText((Join-Path $BinDir 'autodo.cmd'), $shim, (New-Object Text.ASCIIEncoding))
    # An earlier installer put the launcher itself on PATH, where PowerShell runs it before the shim.
    $old = Join-Path $BinDir 'autodo.ps1'
    if (Test-Path -LiteralPath $old) { Remove-Item -LiteralPath $old -Force }
    Remove-Item -LiteralPath $Work -Recurse -Force -ErrorAction SilentlyContinue
    [Console]::Out.WriteLine("Installed the autodo launcher in $BinDir")

    # 4. The user's PATH (user scope only: no administrator rights).
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    if ($null -eq $userPath) { $userPath = '' }
    $entries = @($userPath -split ';' | Where-Object { $_ })
    if ($entries -notcontains $BinDir) {
        if ($OnWindows) {
            [Environment]::SetEnvironmentVariable('Path', (@($entries) + $BinDir) -join ';', 'User')
        }
        [Console]::Out.WriteLine("Added $BinDir to your PATH. Open a new terminal to use the ``autodo`` command there.")
    }

    # 5. Install autodo itself, with this installer's arguments, unless it already is.
    if (Test-Path -LiteralPath $Settings -PathType Leaf) {
        [Console]::Out.WriteLine("$Instance is already installed; its launcher is now up to date. Use ``autodo upgrade`` for a newer version, ``autodo start`` to start it, or ``autodo status``.")
        $global:LASTEXITCODE = 0
        return
    }
    $shell = (Get-Process -Id $PID).Path
    $ErrorActionPreference = 'Continue'
    & $shell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $LauncherDir 'autodo.ps1') install @args
} @args
if ($MyInvocation.MyCommand.CommandType -eq 'ExternalScript') { exit $LASTEXITCODE }
