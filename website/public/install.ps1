# Installs Islam Space Orchestrator on Windows and opens it. Run it again to update.
#
#   powershell -ExecutionPolicy ByPass -c "irm https://eng-islam-mohamed.github.io/islam-space-orchestrator/install.ps1 | iex"
#
# Nothing is needed first. uv (https://docs.astral.sh/uv/) brings a private copy of
# Python, so the Python already on the computer is neither used nor changed.
# No administrator rights are needed.
#
# ISLAM_NO_OPEN=1        installs without opening the app
# UV_NO_MODIFY_PATH=1    leaves PATH alone

function Install-IslamSpace {
    $ErrorActionPreference = 'Stop'
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    function Find-Uv {
        $places = @()
        if ($env:UV_INSTALL_DIR) { $places += Join-Path $env:UV_INSTALL_DIR 'uv.exe' }
        $places += Join-Path $HOME '.local\bin\uv.exe'
        $places += @(Get-Command uv.exe -All -CommandType Application -ErrorAction SilentlyContinue | ForEach-Object { $_.Source })
        foreach ($place in $places) {
            # An older uv does not know Python 3.14 or does not tell Windows about a new PATH.
            if ((Test-Path -LiteralPath $place) -and ((& $place --version) -match '^uv (\d+\.\d+)') -and ([version]$Matches[1] -ge [version]'0.10')) { return $place }
        }
    }

    Write-Host ''
    Write-Host 'Installing Islam Space Orchestrator. This takes a minute or two.' -ForegroundColor Cyan

    $uv = Find-Uv
    if (-not $uv) {
        # A separate process, because this installer refuses to run under the default execution policy.
        & powershell.exe -NoProfile -ExecutionPolicy ByPass -Command 'irm https://astral.sh/uv/install.ps1 | iex' | Out-Host
        $uv = Find-Uv
        if (-not $uv) { throw 'uv could not be installed. Check your internet connection, then run the same command again.' }
    }

    $bin = (& $uv tool dir --bin | Out-String).Trim()
    $islam = Join-Path $bin 'islam.exe'
    $folder = Join-Path (& $uv tool dir | Out-String).Trim() 'islam-space-orchestrator'

    # Windows cannot replace files in use: updating an open app would break it.
    if (Get-Process | Where-Object { $_.Path -and $_.Path.StartsWith("$folder\", 'OrdinalIgnoreCase') }) {
        throw "The app is still open, so nothing was changed. Close it. If the browser version is running, stop it with: islam server stop`nThen run the same command again."
    }

    if (($env:Path -split ';') -notcontains $bin) { $env:Path = "$bin;$env:Path" }
    $install = 'tool', 'install', '--managed-python', '--python', '3.14', '--upgrade', 'islam-space-orchestrator'
    & $uv @install | Out-Host
    # The second try replaces a damaged copy, or one that another tool put in the same place.
    if ($LASTEXITCODE -ne 0) { & $uv @install --force | Out-Host }
    if ($LASTEXITCODE -ne 0) { throw 'The installation did not finish. Check your internet connection, then run the same command again.' }

    if (-not $env:UV_NO_MODIFY_PATH) {
        & $uv tool update-shell | Out-Host
        if ($LASTEXITCODE -ne 0) { throw "Windows could not be told where the app is. Add this folder to PATH: $bin" }
        # What a new window will find first. An older copy can hide the new one.
        $path = [Environment]::ExpandEnvironmentVariables([Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User'))
        $first = $path -split ';' | Where-Object { $_ } | ForEach-Object { $_.Trim('"').TrimEnd('\') + '\islam.exe' } | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
        if ($first -and $first -ne $islam) {
            Write-Host "An older copy is also installed and opens first: $first" -ForegroundColor Yellow
            Write-Host 'Remove it with: pip uninstall islam-space-orchestrator' -ForegroundColor Yellow
        }
    }

    Write-Host ''
    Write-Host 'Installed. To open it next time, open a new window and type:' -ForegroundColor Green
    Write-Host '  islam space orchestrator'
    Write-Host ''
    if (-not $env:ISLAM_NO_OPEN -and -not [Console]::IsInputRedirected -and -not [Console]::IsOutputRedirected) { & $islam space orchestrator }
}

try { Install-IslamSpace }
catch {
    Write-Host ''
    Write-Host $_.Exception.Message -ForegroundColor Red
    # A person needs only the message. A script that runs this needs the failure too.
    if ([Console]::IsOutputRedirected) { throw }
}
