# Removes Islam Space Orchestrator from Windows. Your projects, saved runs and settings are kept.
#
#   powershell -ExecutionPolicy ByPass -c "irm https://eng-islam-mohamed.github.io/islam-space-orchestrator/uninstall.ps1 | iex"

function Uninstall-IslamSpace {
    $ErrorActionPreference = 'Stop'
    $root = if ($env:ISLAM_INSTALL_DIR) { $env:ISLAM_INSTALL_DIR } else { Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'Programs\IslamSpace' }
    $bin = Join-Path $root 'bin'
    if (-not (Test-Path -LiteralPath (Join-Path $bin 'islam.cmd'))) { throw "The app is not installed in $root" }
    if (Get-Process | Where-Object { $_.Path -and $_.Path.StartsWith("$root\", 'OrdinalIgnoreCase') }) {
        throw "The app is still open, so nothing was removed. Close it. If the browser version is running, stop it with: islam server stop`nThen run the same command again."
    }

    # Only what the installer made. Anything else in the folder stays.
    foreach ($name in 'python', 'new', 'python.zip', 'bin\islam.cmd') {
        $item = Join-Path $root $name
        if (Test-Path -LiteralPath $item) { Remove-Item -LiteralPath $item -Recurse -Force }
    }
    $here = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'Microsoft\WindowsApps\islam.cmd'
    if (-not $env:ISLAM_NO_PATH -and -not $env:ISLAM_INSTALL_DIR -and (Test-Path -LiteralPath $here) -and (Get-Content -Raw -LiteralPath $here) -match 'IslamSpace') {
        Remove-Item -LiteralPath $here -Force
    }
    foreach ($folder in $bin, $root) {
        if ((Test-Path -LiteralPath $folder) -and -not (Get-ChildItem -LiteralPath $folder -Force)) { Remove-Item -LiteralPath $folder }
    }

    if (-not $env:ISLAM_NO_PATH) {
        $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $true)
        $old = [string]$key.GetValue('Path', '', 'DoNotExpandEnvironmentNames')
        $path = @($old -split ';' | Where-Object { $_ -and $_.TrimEnd('\') -ne $bin }) -join ';'
        if ($path -ne $old) {
            $key.SetValue('Path', $path, 'ExpandString')
            [Environment]::SetEnvironmentVariable('ISLAM_SPACE_SETUP', '1', 'User')
            [Environment]::SetEnvironmentVariable('ISLAM_SPACE_SETUP', $null, 'User')
        }
        $key.Close()
    }
    Write-Host 'Removed. Your projects, saved runs and settings are kept.' -ForegroundColor Green
}

try { Uninstall-IslamSpace }
catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    if ([Console]::IsOutputRedirected) { throw }
}
