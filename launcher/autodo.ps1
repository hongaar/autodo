# autodo launcher for Windows (capability platform/launcher, LCH-016 to LCH-018, ADR 0013 section 5,
# constitution P14). The PowerShell twin of the POSIX `autodo` launcher.
#
# Installs, runs, upgrades, rolls back and removes the autodo container with WSL containers
# (wslc). It only drives wslc, keeps one settings file, and acts only on containers and volumes
# that carry its own label. https://autodo.now/#windows
#
#   autodo install [--channel stable|next] [--port N] [--lan] [--papers DIR] [--skip-signature-check]
#   autodo papers DIR | --none   keep the readable copy of the papers in DIR, or stop mounting it
#   autodo lan on | off   let other devices at home reach autodo, or only this computer
#   autodo status | logs [-f] | token | start | stop | open
#   autodo upgrade [--check | --skip-signature-check] | rollback
#   autodo uninstall [--purge] | self-update | help
#
# Install and upgrade also register the link that the Update button in the web page opens, for the
# current user. It runs `autodo update-link`, which asks before it upgrades.
#
# Environment: AUTODO_INSTANCE (default autodo), AUTODO_SITE (default https://autodo.now),
# AUTODO_HEALTH_TIMEOUT (seconds, default 180).
#
# When cosign is on PATH, install and upgrade check the image signature against the release
# workflow's identity before pulling, and stop if it doesn't verify. --skip-signature-check skips
# that check for one command.
#
# Written for Windows PowerShell 5.1: no PowerShell 7 syntax.
Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'

function Get-Env([string]$Name, [string]$Default) {
    $value = [Environment]::GetEnvironmentVariable($Name)
    if ([string]::IsNullOrEmpty($value)) { return $Default }
    return $value
}

$OnWindows = ($PSVersionTable.PSEdition -eq 'Desktop') -or ((Test-Path variable:IsWindows) -and $IsWindows)
$Site = Get-Env 'AUTODO_SITE' 'https://autodo.now'
$Instance = Get-Env 'AUTODO_INSTANCE' 'autodo'
$AppData = Get-Env 'APPDATA' ([Environment]::GetFolderPath('ApplicationData'))
$LocalAppData = Get-Env 'LOCALAPPDATA' ([Environment]::GetFolderPath('LocalApplicationData'))
$ConfigDir = Join-Path $AppData 'autodo'
$Settings = Join-Path $ConfigDir "$Instance.env"
$BinDir = Get-Env 'AUTODO_BIN_DIR' (Join-Path (Join-Path $LocalAppData 'autodo') 'bin')
# Only the autodo.cmd shim is on PATH; this launcher lives one folder down (LCH-015, LCH-018).
$LauncherDir = Join-Path $BinDir 'launcher'
$HealthTimeout = Get-Env 'AUTODO_HEALTH_TIMEOUT' '180'
$Tty = Get-Env 'AUTODO_TTY' ''
$Label = 'now.autodo.launcher'
$State = "$Instance-state"
$Pre = "$Instance-state-pre-"
# The update link (LCH-025): what registers the scheme `autodo` for this user. Tests give another key.
$LinkKey = Get-Env 'AUTODO_LINK_KEY' 'HKCU:\Software\Classes\autodo'
$InstallPage = 'https://autodo.now/#windows'
# The release workflow's keyless signing identity (LCH-013); the same values as /install shows.
$Signer = 'https://github.com/hongaar/autodo/.github/workflows/release.yml@refs/heads/main'
$Issuer = 'https://token.actions.githubusercontent.com'
$Runtime = 'wslc'
$Work = $null
$HoldWindow = $false  # the update link's window stays open until the user closes it (LCH-026)

function Say([string]$Text = '') { [Console]::Out.WriteLine($Text) }
function Warn([string]$Text) { [Console]::Error.WriteLine("autodo: $Text") }
function Die([string]$Text) {
    Warn $Text
    Exit-Launcher 1
}
function Exit-Launcher([int]$Code) {
    if ($script:HoldWindow) {
        $script:HoldWindow = $false
        [Console]::Out.Write('Press Enter to close this window. ')
        $null = Read-Confirmation
        Say
    }
    if ($script:Work -and (Test-Path -LiteralPath $script:Work)) {
        Remove-Item -LiteralPath $script:Work -Recurse -Force -ErrorAction SilentlyContinue
    }
    [Console]::Out.Flush()
    exit $Code
}
function Get-Work {
    if (-not $script:Work) {
        $script:Work = Join-Path ([IO.Path]::GetTempPath()) ("autodo-" + [Guid]::NewGuid().ToString('N'))
        New-Item -ItemType Directory -Path $script:Work | Out-Null
    }
    return $script:Work
}

if ($Instance -cnotmatch '^[a-z0-9][a-z0-9_.-]*$') {
    Die "AUTODO_INSTANCE must be lowercase letters, digits, '.', '_' or '-'"
}
if ($HealthTimeout -notmatch '^[0-9]+$') { Die 'AUTODO_HEALTH_TIMEOUT must be a number of seconds' }
$HealthTimeout = [int]$HealthTimeout

# -- settings (LCH-010): parsed key by key, never run -------------------------
$S = [ordered]@{
    runtime = ''; channel = 'stable'; port = '8443'; lan = '0'; papers = ''; image = ''
    version = ''; digest = ''; previous_version = ''; previous_digest = ''
}

function Test-Installed { return (Test-Path -LiteralPath $Settings -PathType Leaf) }

function Read-Settings {
    if (-not (Test-Installed)) { Die "$Instance is not installed, run ``autodo install``" }
    foreach ($line in [IO.File]::ReadAllLines($Settings)) {
        $at = $line.IndexOf('=')
        if ($at -lt 1) { continue }
        $key = $line.Substring(0, $at)
        if ($S.Contains($key)) { $S[$key] = $line.Substring($at + 1) }
    }
    if ($S.runtime -ne 'wslc') { Die "${Settings}: unknown runtime '$($S.runtime)'" }
    if ($S.port -notmatch '^[0-9]+$') { Die "${Settings}: port must be a number" }
}

function Save-Settings {
    New-Item -ItemType Directory -Force -Path $ConfigDir | Out-Null
    $lines = @("# autodo launcher settings for $Instance (no secrets; rewritten by the launcher)")
    foreach ($key in $S.Keys) { $lines += "$key=$($S[$key])" }
    $tmp = "$Settings.tmp.$PID"
    [IO.File]::WriteAllText($tmp, (($lines -join "`n") + "`n"), (New-Object Text.UTF8Encoding $false))
    Move-Item -LiteralPath $tmp -Destination $Settings -Force
}

# -- the runtime (LCH-002, LCH-017): every call goes through Invoke-Rt -------
# Runs wslc and returns its output lines; $LASTEXITCODE holds its exit code. A native command's
# stderr must not stop the script (Windows PowerShell 5.1 turns it into an error record).
function Invoke-Rt {
    $ErrorActionPreference = 'Continue'
    $output = & $Runtime @args 2>$null
    return $output
}
function Test-Rt {
    $ErrorActionPreference = 'Continue'
    $null = & $Runtime @args 2>$null
    return ($LASTEXITCODE -eq 0)
}

function Find-Runtime {
    if (-not (Get-Command $Runtime -ErrorAction SilentlyContinue)) {
        Die "autodo on Windows runs in WSL containers and needs WSL 3.0.5 or later with wslc. Install or update WSL first: $InstallPage"
    }
}

# The first object of `wslc inspect --format json`, or $null.
function Get-Inspect([string]$Type, [string]$Name) {
    $text = Invoke-Rt inspect --type $Type --format json $Name
    if ($LASTEXITCODE -ne 0 -or -not $text) { return $null }
    $parsed = (($text | Out-String) | ConvertFrom-Json)
    $items = @($parsed)
    if ($items.Count -eq 0) { return $null }
    return $items[0]
}
function Get-VolumeInfo([string]$Name) {
    $text = Invoke-Rt volume inspect $Name
    if ($LASTEXITCODE -ne 0 -or -not $text) { return $null }
    $items = @((($text | Out-String) | ConvertFrom-Json))
    if ($items.Count -eq 0) { return $null }
    return $items[0]
}
function Get-LabelValue($Labels) {
    if ($null -eq $Labels) { return '' }
    $property = $Labels.PSObject.Properties[$Label]
    if ($null -eq $property) { return '' }
    return [string]$property.Value
}

function Test-Container { return ($null -ne (Get-Inspect 'container' $Instance)) }
function Get-ContainerState {
    $info = Get-Inspect 'container' $Instance
    if ($null -eq $info) { return 'missing' }
    return [string]$info.State.Status
}
function Test-Volume([string]$Name) { return ($null -ne (Get-VolumeInfo $Name)) }

# LCH-011: only what the launcher created.
function Assert-OwnContainer {
    $info = Get-Inspect 'container' $Instance
    if ($null -eq $info) { return }
    if ((Get-LabelValue $info.Config.Labels) -ne $Instance) {
        Die "container $Instance was not created by the autodo launcher, and the launcher only manages what it created. Stop and rename or remove it yourself first (see $InstallPage)."
    }
}
function Assert-OwnVolume([string]$Name) {
    $info = Get-VolumeInfo $Name
    if ($null -eq $info) { return }
    if ((Get-LabelValue $info.Labels) -ne $Instance) {
        Die "volume $Name was not created by the autodo launcher, and the launcher only manages what it created. It was left as it is."
    }
}
function Get-Copies {
    $names = Invoke-Rt volume ls --filter "label=$Label=$Instance" -q
    return @($names | Where-Object { $_ -and $_.StartsWith($Pre) })
}

# -- releases.json and downloads ----------------------------------------------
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

function Get-Sha256([string]$Path) {
    $sha = [Security.Cryptography.SHA256]::Create()
    $stream = [IO.File]::OpenRead($Path)
    try {
        $bytes = $sha.ComputeHash($stream)
    } finally {
        $stream.Dispose()
        $sha.Dispose()
    }
    return (($bytes | ForEach-Object { $_.ToString('x2') }) -join '')
}

$N = @{ image = ''; version = ''; digest = ''; changelog = '' }
function Read-Newest([string]$Channel) {
    $file = Join-Path (Get-Work) 'releases.json'
    if (-not (Get-Download 'releases.json' $file)) { Die "could not download releases.json from $Site" }
    try {
        $releases = [IO.File]::ReadAllText($file) | ConvertFrom-Json
    } catch {
        Die 'could not read releases.json'
    }
    $entry = $null
    if ($releases.PSObject.Properties['channels'] -and $releases.channels -and $releases.channels.PSObject.Properties[$Channel]) {
        $entry = $releases.channels.$Channel
    }
    if ($null -eq $entry -or -not ($entry.PSObject.Properties['version'] -or $entry.PSObject.Properties['digest'])) {
        Die "there is no release on the $Channel channel yet"
    }
    foreach ($key in @('image', 'version', 'digest', 'changelog')) {
        $value = ''
        if ($entry.PSObject.Properties[$key]) { $value = [string]$entry.$key }
        $N[$key] = $value
    }
    if ($N.digest -cnotmatch '^sha256:[0-9a-f]{64}$') { Die 'could not read releases.json: bad digest' }
    if ($N.version -cnotmatch '^[0-9]+\.[0-9]+\.[0-9]+(-rc\.[0-9]+)?$') { Die 'could not read releases.json: bad version' }
    if ($N.image -cnotmatch '^[a-z0-9][a-z0-9.:/_-]*$') { Die 'could not read releases.json: bad image' }
}

# SemVer order (REL-002): -1, 0 or 1. A release candidate sorts below its release.
function Get-VersionKey([string]$Version) {
    $rc = 999999
    $core = $Version
    $at = $Version.IndexOf('-rc.')
    if ($at -ge 0) {
        $rc = [int]$Version.Substring($at + 4)
        $core = $Version.Substring(0, $at)
    }
    $parts = $core.Split('.')
    return ('{0:D9}{1:D9}{2:D9}{3:D9}' -f [int]$parts[0], [int]$parts[1], [int]$parts[2], $rc)
}
function Compare-Version([string]$A, [string]$B) {
    return [Math]::Sign([string]::CompareOrdinal((Get-VersionKey $A), (Get-VersionKey $B)))
}

# -- the container ------------------------------------------------------------
function Get-Url { return "https://localhost:$($S.port)/" }

# -- the update link (LCH-025, P14) ---------------------------------------------
# Only the default instance has the link, so another one never takes it over.
function Test-Link {
    return (($Instance -ceq 'autodo') -and $OnWindows -and (Test-Path -LiteralPath "$LinkKey\shell\open\command"))
}

# The command holds no %1: the link's text never reaches the launcher (LCH-026.c).
function Register-Link {
    $launcher = Join-Path $LauncherDir 'autodo.ps1'
    if ($Instance -cne 'autodo' -or -not $OnWindows -or -not (Test-Path -LiteralPath $launcher -PathType Leaf)) { return }
    $powershell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    try {
        $null = New-Item -Force -Path "$LinkKey\shell\open\command"
        Set-ItemProperty -LiteralPath $LinkKey -Name '(default)' -Value 'URL:Update autodo'
        Set-ItemProperty -LiteralPath $LinkKey -Name 'URL Protocol' -Value ''
        Set-ItemProperty -LiteralPath "$LinkKey\shell\open\command" -Name '(default)' -Value "`"$powershell`" -NoProfile -ExecutionPolicy Bypass -File `"$launcher`" update-link"
    } catch {
        Remove-Link
        Say "Updating from the web page isn't available: the link for it could not be registered. ``autodo upgrade`` works."
    }
}

function Remove-Link {
    if ($Instance -ceq 'autodo' -and $OnWindows -and (Test-Path -LiteralPath $LinkKey)) {
        Remove-Item -LiteralPath $LinkKey -Recurse -Force -ErrorAction SilentlyContinue
    }
}

function Start-Container([string]$Ref) {
    if ($S.lan -eq '1') { $publish = "$($S.port):8443" } else { $publish = "127.0.0.1:$($S.port):8443" }
    # AUTODO_RUNTIME tells the app that wslc delivers this computer's connections from a link-local
    # address (CTR-005.c). wslc has no --security-opt to turn new privileges off with (LCH-017).
    $runArgs = @('run', '-d', '--name', $Instance, '--label', "$Label=$Instance", '--restart', 'always',
        '--cap-drop', 'ALL', '-p', $publish, '-e', 'AUTODO_RUNTIME=wslc')
    # Tells the app that the link is there, so it can offer Update (REL-025).
    if (Test-Link) { $runArgs += @('-e', 'AUTODO_UPDATE_LINK=1') }
    $runArgs += @('-v', "${State}:/state")
    if ($S.papers) {
        # The one host folder (LCH-022, P14): the readable copy of the papers.
        $runArgs += @('-v', "$($S.papers):/papers", '-e', "AUTODO_PAPERS_HOST_PATH=$($S.papers)")
    }
    $runArgs += $Ref
    $null = Invoke-Rt @runArgs
    if ($LASTEXITCODE -ne 0) { Die "could not start the $Instance container from $Ref" }
}

function Test-Healthy { return (Test-Rt exec $Instance autodo healthcheck) }

function Wait-Healthy {
    $waited = 0
    while ($true) {
        if (Test-Healthy) { return $true }
        if ($waited -ge $HealthTimeout) { return $false }
        Start-Sleep -Seconds 1
        $waited += 1
    }
}

function Resolve-PapersFolder([string]$Folder) {
    if (-not $Folder -or -not (Test-Path -LiteralPath $Folder -PathType Container)) {
        Die "the folder $Folder does not exist; make it first, then run this again"
    }
    return (Resolve-Path -LiteralPath $Folder).ProviderPath
}

function Remove-Container { if (Test-Container) { $null = Invoke-Rt remove -f $Instance } }

function New-Volume([string]$Name) { $null = Invoke-Rt volume create --label "$Label=$Instance" $Name }

# Copy one volume into another with a short-lived container of an installed image (design D5).
function Copy-Volume([string]$From, [string]$To, [string]$Image) {
    return (Test-Rt run --rm --network none --user 0:0 --entrypoint sh -v "${From}:/from:ro" -v "${To}:/to" $Image -c 'find /to -mindepth 1 -delete && cp -a /from/. /to/')
}

# Check the signature of <ref> (image@digest) when cosign is installed (LCH-013, LCH-014).
function Test-Signature([string]$Ref, [string]$Version, [bool]$Skip) {
    if ($Skip) {
        Warn "signature check skipped (--skip-signature-check): $Ref is not verified"
        return $true
    }
    if (-not (Get-Command cosign -ErrorAction SilentlyContinue)) { return $true }
    $ErrorActionPreference = 'Continue'
    $out = & cosign verify $Ref --certificate-identity $Signer --certificate-oidc-issuer $Issuer 2>&1
    if ($LASTEXITCODE -eq 0) {
        $at = $Ref.IndexOf('@sha256:')
        Say "Signature verified: $($Ref.Substring(0, $at + 20))"
        return $true
    }
    Warn "the image signature of autodo $Version did not verify against the release workflow ($Ref). cosign said:"
    @($out) | Select-Object -Last 20 | ForEach-Object { [Console]::Error.WriteLine([string]$_) }
    Warn 'This can also mean cosign could not reach Sigstore. To run this image anyway, add --skip-signature-check.'
    return $false
}

function Get-Token {
    $ErrorActionPreference = 'Continue'
    $lines = & $Runtime logs $Instance 2>&1
    $found = @($lines | ForEach-Object { [string]$_ } | Where-Object { $_ -match 'setup token: ' })
    if ($found.Count -eq 0) { return '' }
    $last = $found[$found.Count - 1]
    return $last.Substring($last.IndexOf('setup token: '))
}

function Show-LastLogs {
    $ErrorActionPreference = 'Continue'
    & $Runtime logs --tail 20 $Instance 2>&1 | ForEach-Object { [Console]::Error.WriteLine([string]$_) }
}

# -- commands -----------------------------------------------------------------
function Invoke-Install([string[]]$Options) {
    $channel = 'stable'; $port = '8443'; $lan = '0'; $skip = $false; $papers = ''
    for ($i = 0; $i -lt $Options.Count; $i++) {
        switch -CaseSensitive ($Options[$i]) {
            '--channel' { if ($i + 1 -ge $Options.Count) { Die '--channel needs stable or next' }; $i++; $channel = $Options[$i] }
            '--port' { if ($i + 1 -ge $Options.Count) { Die '--port needs a number' }; $i++; $port = $Options[$i] }
            '--lan' { $lan = '1' }
            '--papers' { if ($i + 1 -ge $Options.Count) { Die '--papers needs a folder' }; $i++; $papers = Resolve-PapersFolder $Options[$i] }
            '--backup' { Die '--backup is gone: autodo keeps its data in its volume, and you connect cloud storage in the app (Settings, Cloud storage)' }
            '--skip-signature-check' { $skip = $true }
            default { Die "unknown option for install: $($Options[$i])" }
        }
    }
    if ($channel -cne 'stable' -and $channel -cne 'next') { Die '--channel must be stable or next' }
    if ($port -notmatch '^[0-9]+$') { Die '--port must be a number' }
    if ([long]$port -lt 1 -or [long]$port -gt 65535) { Die '--port must be between 1 and 65535' }
    if (Test-Installed) {
        Die "$Instance is already installed. Use ``autodo upgrade`` for a newer version, ``autodo start`` to start it, or ``autodo status``."
    }

    Find-Runtime
    if (Test-Container) {
        Assert-OwnContainer
        Die "a container named $Instance already exists; remove it with ``wslc remove -f $Instance`` and try again"
    }
    Assert-OwnVolume $State
    Read-Newest $channel
    $ref = "$($N.image)@$($N.digest)"
    Say "Installing autodo $($N.version) ($channel) with wslc..."
    if (-not (Test-Signature $ref $N.version $skip)) { Die 'nothing was installed' }
    $null = Invoke-Rt pull $ref
    if ($LASTEXITCODE -ne 0) { Die "could not pull $ref; nothing was installed" }
    if (-not (Test-Volume $State)) { New-Volume $State }

    $S.runtime = $Runtime; $S.channel = $channel; $S.port = $port; $S.lan = $lan; $S.papers = $papers
    $S.image = $N.image; $S.version = $N.version; $S.digest = $N.digest
    Register-Link
    Start-Container $ref
    Save-Settings
    if (-not (Wait-Healthy)) {
        Show-LastLogs
        Die "autodo did not become healthy within $HealthTimeout seconds. See ``autodo logs``; ``autodo uninstall`` starts over."
    }
    Say "autodo $($N.version) is running: $(Get-Url)"
    $token = Get-Token
    if ($token) { Say $token }
    Say 'Open the URL, enter the setup token, and follow the wizard. `autodo open` opens it for you.'
}

function Invoke-Status {
    Read-Settings
    $state = Get-ContainerState
    $health = ''
    if ($state -eq 'running') {
        if (Test-Healthy) { $health = ', healthy' } else { $health = ', unhealthy' }
    }
    $short = $S.digest
    if ($short.StartsWith('sha256:')) { $short = $short.Substring(7) }
    if ($short.Length -gt 12) { $short = $short.Substring(0, 12) }
    Say "autodo $($S.version) ($($S.channel))"
    Say "image    $($S.image)@sha256:$short"
    Say "state    $state$health"
    Say "url      $(Get-Url)"
    if ($S.lan -eq '1') { Say "lan      on: published on all addresses (port $($S.port))" }
    else { Say 'lan      off: this computer only' }
}

function Invoke-Token {
    Read-Settings
    $token = Get-Token
    if (-not $token) {
        Die 'no setup token in the log: autodo is probably set up already, so sign in instead. `autodo logs` shows the whole log.'
    }
    Say $token.Substring('setup token: '.Length)
}

function Invoke-Logs([string[]]$Options) {
    Read-Settings
    $follow = $false
    if ($Options.Count -gt 0) {
        if ($Options[0] -ceq '-f' -or $Options[0] -ceq '--follow') { $follow = $true }
        else { Die "unknown option for logs: $($Options[0])" }
    }
    $ErrorActionPreference = 'Continue'
    if ($follow) { & $Runtime logs -f $Instance } else { & $Runtime logs $Instance }
    Exit-Launcher $LASTEXITCODE
}

# LCH-022: mount a folder for the readable copy of the papers, or stop mounting it, by recreating
# the container from the same digest with the saved flags. The state volume is not touched.
function Invoke-Papers([string[]]$Options) {
    if ($Options.Count -ne 1) { Die 'use `autodo papers DIR` or `autodo papers --none`' }
    $folder = ''
    if ($Options[0] -cne '--none') { $folder = Resolve-PapersFolder $Options[0] }
    Read-Settings
    Find-Runtime
    Assert-OwnContainer
    $S.papers = $folder
    Remove-Container
    Start-Container "$($S.image)@$($S.digest)"
    Save-Settings
    if (-not (Wait-Healthy)) { Die "autodo did not become healthy within $HealthTimeout seconds; see ``autodo logs``" }
    if ($folder) {
        Say "autodo keeps a readable copy of the papers in $folder once you turn it on in the app."
    } else {
        Say 'autodo no longer has a papers folder on this computer. Files it wrote there are left as they are.'
    }
}

# LCH-023: publish on all addresses, or on 127.0.0.1 only, by recreating the container from the
# same digest with the saved flags. The state volume is not touched.
function Invoke-Lan([string[]]$Options) {
    $lan = ''
    if ($Options.Count -eq 1 -and $Options[0] -ceq 'on') { $lan = '1' }
    if ($Options.Count -eq 1 -and $Options[0] -ceq 'off') { $lan = '0' }
    if (-not $lan) { Die 'use `autodo lan on` or `autodo lan off`' }
    Read-Settings
    if ($S.lan -eq $lan) {
        Say "LAN access is already $($Options[0])."
        return
    }
    Find-Runtime
    Assert-OwnContainer
    $S.lan = $lan
    Remove-Container
    Start-Container "$($S.image)@$($S.digest)"
    Save-Settings
    if (-not (Wait-Healthy)) { Die "autodo did not become healthy within $HealthTimeout seconds; see ``autodo logs``" }
    if ($lan -eq '1') {
        Say "autodo now listens on all addresses of this computer (port $($S.port))."
        Say 'Other devices reach it once Open on the home network is on in the Back office, under Settings:'
        Say '  https://autodo.now/docs/getting-started#phone'
    } else {
        Say "autodo now listens on this computer only: $(Get-Url)"
    }
}

function Invoke-Start {
    Read-Settings
    Assert-OwnContainer
    if (-not (Test-Container)) { Die "the $Instance container is missing; ``autodo rollback`` or ``autodo upgrade`` recreates it" }
    $null = Invoke-Rt start $Instance
    Say "autodo started: $(Get-Url)"
}

function Invoke-Stop {
    Read-Settings
    Assert-OwnContainer
    $null = Invoke-Rt stop $Instance
    Say 'autodo stopped. `autodo start` starts it again.'
}

function Invoke-Open {
    Read-Settings
    $u = Get-Url
    Say $u
    try {
        if ($OnWindows) {
            Start-Process $u
        } elseif (Get-Command xdg-open -ErrorAction SilentlyContinue) {
            $ErrorActionPreference = 'Continue'
            & xdg-open $u *> $null
        }
    } catch {
        Warn "could not open a browser; open $u yourself"
    }
}

function Invoke-Upgrade([string[]]$Options) {
    $check = $false; $skip = $false
    if ($Options.Count -gt 1) { Die 'upgrade takes one option at most' }
    if ($Options.Count -eq 1) {
        switch -CaseSensitive ($Options[0]) {
            '--check' { $check = $true }
            '--skip-signature-check' { $skip = $true }
            default { Die "unknown option for upgrade: $($Options[0])" }
        }
    }
    Read-Settings
    Read-Newest $S.channel
    $order = Compare-Version $S.version $N.version
    if ($order -eq 0) {
        Say "autodo $($S.version) is up to date ($($S.channel))."
        return
    }
    if ($order -eq 1) {
        Say "autodo $($S.version) is newer than the newest on $($S.channel) ($($N.version)); nothing to do."
        return
    }
    if ($check) {
        Say "autodo $($N.version) is available (installed: $($S.version))."
        Say "What's new: $($N.changelog)"
        Say 'Run `autodo upgrade` to install it.'
        return
    }

    Assert-OwnContainer
    Assert-OwnVolume $State
    $oldVersion = $S.version
    $oldRef = "$($S.image)@$($S.digest)"
    $newRef = "$($N.image)@$($N.digest)"
    $copy = "$Pre$oldVersion"
    Assert-OwnVolume $copy
    Say "Upgrading autodo $oldVersion -> $($N.version). What's new: $($N.changelog)"
    if (-not (Test-Signature $newRef $N.version $skip)) { Die "nothing was changed; autodo $oldVersion keeps running" }
    $null = Invoke-Rt pull $newRef
    if ($LASTEXITCODE -ne 0) { Die "could not pull $newRef; nothing was changed" }

    if (Test-Container) { $null = Invoke-Rt stop $Instance }
    if (Test-Volume $copy) { $null = Invoke-Rt volume rm $copy }
    New-Volume $copy
    if (-not (Copy-Volume $State $copy $oldRef)) {
        $null = Invoke-Rt start $Instance
        Die "could not copy the state before upgrading; autodo $oldVersion is running again, nothing was changed"
    }
    Remove-Container
    Register-Link
    Start-Container $newRef
    if (Wait-Healthy) {
        $dropped = $S.previous_digest
        $S.previous_version = $oldVersion; $S.previous_digest = $S.digest
        $S.image = $N.image; $S.version = $N.version; $S.digest = $N.digest
        Save-Settings
        Remove-OldCopies
        if ($dropped -and $dropped -ne $S.previous_digest -and $dropped -ne $S.digest) {
            $null = Invoke-Rt rmi "$($S.image)@$dropped"
        }
        Say "autodo is upgraded to $($N.version): $(Get-Url)"
        Say "The state from before is kept in volume $copy; ``autodo rollback`` returns to $oldVersion."
        return
    }

    Warn "autodo $($N.version) did not become healthy; its last log lines:"
    Show-LastLogs
    Remove-Container
    if (-not (Copy-Volume $copy $State $oldRef)) {
        Die "autodo $($N.version) did not start, and restoring the state failed. The state from before is in volume $copy."
    }
    Start-Container $oldRef
    if (-not (Wait-Healthy)) {
        Die "autodo $($N.version) did not start, and $oldVersion did not come back either. The state from before is in volume $copy; see ``autodo logs``."
    }
    Die "autodo $($N.version) did not start, so autodo $oldVersion is running again with the state from before the upgrade."
}

# LCH-026: what the update link runs. It takes nothing from the link and asks before it upgrades.
function Invoke-UpdateLink {
    if (-not (Test-Terminal)) {
        Die "this opens from the Update button in autodo's web page; in a terminal, use ``autodo upgrade``"
    }
    $script:HoldWindow = $true
    try { Confirm-Upgrade } catch { Die "the update stopped: $_" }
}

function Confirm-Upgrade {
    Read-Settings
    Read-Newest $S.channel
    if ((Compare-Version $S.version $N.version) -ge 0) {
        Say "autodo $($S.version) is up to date ($($S.channel))."
        return
    }
    Say "autodo on this computer: $($S.version)"
    Say "The newest version:      $($N.version)"
    Say "What's new: $($N.changelog)"
    Say
    Say 'Updating takes a few minutes. After that you log in to autodo again.'
    [Console]::Out.Write('Update now? [y/N] ')
    $answer = Read-Confirmation
    if ($answer -in @('y', 'yes')) { Invoke-Upgrade @() } else { Say 'Nothing was changed.' }
}

# Keep the two newest pre-upgrade copies.
function Remove-OldCopies {
    $sorted = @(Get-Copies | Sort-Object -Descending -Property { Get-VersionKey $_.Substring($Pre.Length) })
    for ($i = 2; $i -lt $sorted.Count; $i++) { $null = Invoke-Rt volume rm $sorted[$i] }
}

function Invoke-Rollback {
    Read-Settings
    $copy = "$Pre$($S.previous_version)"
    if (-not $S.previous_version -or -not $S.previous_digest -or -not (Test-Volume $copy)) {
        Die 'there is no earlier version to return to'
    }
    Assert-OwnContainer
    Assert-OwnVolume $State
    Assert-OwnVolume $copy
    $ref = "$($S.image)@$($S.previous_digest)"
    if (-not (Test-Rt inspect --type image --format json $ref)) {
        $null = Invoke-Rt pull $ref
        if ($LASTEXITCODE -ne 0) { Die "could not pull $ref; nothing was changed" }
    }
    Say "Rolling back autodo $($S.version) -> $($S.previous_version)..."
    if (Test-Container) { $null = Invoke-Rt stop $Instance }
    Remove-Container
    if (-not (Copy-Volume $copy $State $ref)) { Die "restoring the state from $copy failed" }
    $version = $S.version; $digest = $S.digest
    $S.version = $S.previous_version; $S.digest = $S.previous_digest
    $S.previous_version = $version; $S.previous_digest = $digest
    Start-Container $ref
    Save-Settings
    if (-not (Wait-Healthy)) { Die "autodo $($S.version) did not become healthy after the rollback; see ``autodo logs``" }
    Say "autodo $($S.version) is running again with the state from before the upgrade: $(Get-Url)"
}

function Test-Terminal {
    if ($Tty) { return (Test-Path -LiteralPath $Tty -PathType Leaf) }
    return (-not [Console]::IsInputRedirected -and [Environment]::UserInteractive)
}

function Read-Confirmation {
    if (-not (Test-Terminal)) { return $null }
    if ($Tty) {
        $lines = @([IO.File]::ReadAllLines($Tty))
        if ($lines.Count -eq 0) { return '' }
        return $lines[0]
    }
    return [Console]::ReadLine()
}

function Invoke-Uninstall([string[]]$Options) {
    $purge = $false
    if ($Options.Count -gt 0) {
        if ($Options[0] -ceq '--purge') { $purge = $true } else { Die "unknown option for uninstall: $($Options[0])" }
    }
    Read-Settings
    Assert-OwnContainer
    Assert-OwnVolume $State
    if ($purge) {
        Say "This deletes autodo's data in volume $State and every earlier copy of it."
        Say 'Only the cloud copy and your recovery key restore the data.'
        [Console]::Out.Write("Type the instance name ($Instance) to delete it: ")
        $answer = Read-Confirmation
        if ($null -eq $answer) {
            Say
            Die '--purge needs a terminal to confirm; nothing was removed'
        }
        if ($answer -cne $Instance) { Die "that is not '$Instance'; nothing was removed" }
    }
    Remove-Container
    foreach ($digest in @($S.digest, $S.previous_digest)) {
        if ($digest) { $null = Invoke-Rt rmi "$($S.image)@$digest" }
    }
    if ($purge) {
        foreach ($name in @(Get-Copies) + @($State)) {
            if (Test-Volume $name) { $null = Invoke-Rt volume rm $name }
        }
        Say "autodo's data is deleted."
    } else {
        Say "Your data is kept in volume $State. ``autodo install`` uses it again;"
        Say "``wslc volume rm $State`` deletes it, as does ``autodo uninstall --purge``."
    }
    Remove-Link
    Remove-Item -LiteralPath $Settings -Force
    # The launcher goes too, unless another instance still uses it.
    if (-not (Get-ChildItem -LiteralPath $ConfigDir -Filter '*.env' -ErrorAction SilentlyContinue)) {
        foreach ($path in @((Join-Path $BinDir 'autodo.ps1'), (Join-Path $BinDir 'autodo.cmd'), $LauncherDir)) {
            if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Recurse -Force }
        }
        Remove-Item -LiteralPath $ConfigDir -Force -ErrorAction SilentlyContinue
    }
    Say 'autodo is uninstalled.'
}

function Invoke-SelfUpdate {
    $work = Get-Work
    $new = Join-Path $work 'autodo.ps1'
    $sums = Join-Path $work 'SHA256SUMS'
    if (-not (Get-Download 'autodo.ps1' $new)) { Die "could not download the launcher from $Site" }
    if (-not (Get-Download 'SHA256SUMS' $sums)) { Die "could not download SHA256SUMS from $Site" }
    $want = ''
    foreach ($line in [IO.File]::ReadAllLines($sums)) {
        $parts = $line -split '\s+', 2
        if ($parts.Count -eq 2 -and ($parts[1] -ceq 'autodo.ps1' -or $parts[1] -ceq '*autodo.ps1')) { $want = $parts[0] }
    }
    if (-not $want -or (Get-Sha256 $new) -ne $want.ToLowerInvariant()) {
        Die 'the downloaded launcher does not match its checksum; the current one is kept'
    }
    New-Item -ItemType Directory -Force -Path $LauncherDir | Out-Null
    $staged = Join-Path $LauncherDir ".autodo.new.$PID.ps1"
    Copy-Item -LiteralPath $new -Destination $staged -Force
    Move-Item -LiteralPath $staged -Destination (Join-Path $LauncherDir 'autodo.ps1') -Force
    $shim = "@goto #_undefined_# 2>NUL || powershell -NoProfile -ExecutionPolicy Bypass -File ""%~dp0launcher\autodo.ps1"" %*`r`n"
    [IO.File]::WriteAllText((Join-Path $BinDir 'autodo.cmd'), $shim, (New-Object Text.ASCIIEncoding))
    # An earlier installer put the launcher itself on PATH, where PowerShell runs it before the shim.
    $old = Join-Path $BinDir 'autodo.ps1'
    if (Test-Path -LiteralPath $old) { Remove-Item -LiteralPath $old -Force }
    Say 'The autodo launcher is up to date.'
}

function Show-Usage {
    $text = [IO.File]::ReadAllLines($PSCommandPath)
    foreach ($line in $text) {
        if ($line.StartsWith('Set-StrictMode')) { break }
        Say ($line -replace '^# ?', '')
    }
}

$command = 'help'
$rest = @()
if ($args.Count -gt 0) { $command = [string]$args[0] }
if ($args.Count -gt 1) { $rest = [string[]]$args[1..($args.Count - 1)] }
switch -CaseSensitive ($command) {
    'install' { Invoke-Install $rest }
    'status' { Invoke-Status }
    'logs' { Invoke-Logs $rest }
    'token' { Invoke-Token }
    'start' { Invoke-Start }
    'stop' { Invoke-Stop }
    'open' { Invoke-Open }
    'upgrade' { Invoke-Upgrade $rest }
    'update-link' { Invoke-UpdateLink }
    'rollback' { Invoke-Rollback }
    'papers' { Invoke-Papers $rest }
    'lan' { Invoke-Lan $rest }
    'uninstall' { Invoke-Uninstall $rest }
    'self-update' { Invoke-SelfUpdate }
    { $_ -in @('help', '-h', '--help') } { Show-Usage }
    default { Show-Usage; Exit-Launcher 2 }
}
Exit-Launcher 0
