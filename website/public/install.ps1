# Installs Islam Space Orchestrator on Windows and opens it. Run it again to update or repair.
#
#   powershell -ExecutionPolicy ByPass -c "irm https://eng-islam-mohamed.github.io/islam-space-orchestrator/install.ps1 | iex"
#
# Nothing is needed first, and no administrator rights. The app gets its own copy of the
# official Python from python.org. That copy is signed, so Windows runs it even with
# Smart App Control on. The Python already on the computer is neither used nor changed.
#
# Everything goes into one folder: %LOCALAPPDATA%\Programs\IslamSpace
# One small text file, islam.cmd, also goes into %LOCALAPPDATA%\Microsoft\WindowsApps. Every window
# already looks for commands there, so the command works at once in the window that is open now.
#
# ISLAM_NO_OPEN=1        installs without opening the app
# ISLAM_NO_PATH=1        leaves PATH alone
# ISLAM_INSTALL_DIR      another folder
# ISLAM_PACKAGE          another package or file than the published one, for tests

function Install-IslamSpace {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    $version = '3.14.11'
    $builds = @{
        AMD64 = 'amd64', '3cc72b5a42e613a1927f9fcf8c595760164fb488ec86db37bda4d6c6f0e75d6e'
        ARM64 = 'arm64', '4aebca86f3c049fbea42fc3b22991b5e8db01e6f9ec705e9d7b1253c649039af'
    }
    $package = if ($env:ISLAM_PACKAGE) { $env:ISLAM_PACKAGE } else { 'islam-space-orchestrator' }
    $root = if ($env:ISLAM_INSTALL_DIR) { $env:ISLAM_INSTALL_DIR } else { Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'Programs\IslamSpace' }
    $private = Join-Path $root 'python'
    $python = Join-Path $private 'python.exe'
    $bin = Join-Path $root 'bin'
    $islam = Join-Path $bin 'islam.cmd'
    $open = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'Microsoft\WindowsApps'
    $here = Join-Path $open 'islam.cmd'

    # Runs the private Python apart from the settings of any other Python. True when it worked.
    function Test-Python([string]$code) {
        if (-not (Test-Path -LiteralPath $python)) { return $false }
        try { & $python -I -c "import sys`ntry:`n $code`nexcept Exception: sys.exit(1)" | Out-Null; return $LASTEXITCODE -eq 0 } catch { return $false }
    }

    function Install-Python {
        $machine = (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Environment').PROCESSOR_ARCHITECTURE
        $build = $builds[$machine]
        if (-not $build) { throw "The app needs a 64-bit Windows. This one is: $machine" }
        $new = Join-Path $root 'new'
        $zip = Join-Path $root 'python.zip'
        if (Test-Path -LiteralPath $new) { Remove-Item -LiteralPath $new -Recurse -Force }
        for ($try = 1; ; $try++) {
            try {
                Invoke-WebRequest -UseBasicParsing "https://www.python.org/ftp/python/$version/python-$version-$($build[0]).zip" -OutFile $zip
                $hash = [Security.Cryptography.SHA256]::Create()
                $stream = [IO.File]::OpenRead($zip)
                try { $found = [BitConverter]::ToString($hash.ComputeHash($stream)).Replace('-', '').ToLower() } finally { $stream.Dispose() }
                if ($found -ne $build[1]) { throw 'the file arrived damaged.' }
                break
            }
            catch {
                if ($try -ge 3) { throw "Python could not be downloaded from python.org: $($_.Exception.Message)`nCheck your internet connection, then run the same command again." }
                Start-Sleep -Seconds (2 * $try)
            }
        }
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        [IO.Compression.ZipFile]::ExtractToDirectory($zip, $new)
        Remove-Item -LiteralPath $zip -Force
        if (Test-Path -LiteralPath $private) { Remove-Item -LiteralPath $private -Recurse -Force }
        Move-Item -LiteralPath $new -Destination $private
        try { & $python -I -c 'import ssl, sqlite3, ctypes' | Out-Host }
        catch { throw "Windows did not let Python start: $($_.Exception.Message)" }
        if ($LASTEXITCODE -ne 0) { throw ('Windows did not let Python start. Error 0x{0:x8}.' -f $LASTEXITCODE) }
    }

    # The copy of the app that opens with these folders in PATH.
    function Find-App([string]$path) {
        $path -split ';' | Where-Object { $_ } | ForEach-Object { $folder = $_.Trim('"').TrimEnd('\'); "$folder\islam.exe", "$folder\islam.cmd" } | Where-Object { [IO.File]::Exists($_) } | Select-Object -First 1
    }

    function Install-Package([string[]]$names) {
        & $python -I -m pip --isolated install --quiet --no-cache-dir --disable-pip-version-check --no-warn-script-location --retries 5 --upgrade --only-binary :all: @names | Out-Host
        return $LASTEXITCODE -eq 0
    }

    Write-Host ''
    Write-Host 'Installing Islam Space Orchestrator. This takes a minute or two.' -ForegroundColor Cyan
    if ([Environment]::OSVersion.Version.Major -lt 10) { throw 'The app needs Windows 10 or Windows 11.' }

    # Windows cannot replace files in use: updating an open app would break it.
    if (Get-Process | Where-Object { $_.Path -and $_.Path.StartsWith("$root\", 'OrdinalIgnoreCase') }) {
        throw "The app is still open, so nothing was changed. Close it. If the browser version is running, stop it with: islam server stop`nThen run the same command again."
    }
    New-Item -ItemType Directory -Force $bin | Out-Null

    $works = 'import islam_space_orchestrator.cli, islam_space_orchestrator.api, islam_space_orchestrator.server, islam_space_orchestrator.terminal'
    $fresh = $false
    for ($try = 1; ; $try++) {
        if (-not (Test-Python "import ssl, pip; sys.exit(sys.version.split()[0] != '$version')")) {
            Write-Host '  1 of 3  Python'
            Install-Python
            $fresh = $true
        }
        Write-Host '  2 of 3  The app and its libraries'
        $installed = Install-Package $package
        if ($installed -and (Test-Python $works)) { break }
        # A damaged copy is replaced once. A new copy that fails would fail again.
        if ($fresh) {
            if (-not $installed) { throw "The app could not be installed. The reason is above. Check your internet connection, then run the same command again." }
            & $python -I -c $works | Out-Host
            throw 'The app was installed, but it does not start. The reason is above.'
        }
        Remove-Item -LiteralPath $private -Recurse -Force
    }

    Write-Host '  3 of 3  Checking'
    # Smart App Control blocks files that few people have used yet. Older versions of these two
    # are usually allowed. The app also works without them.
    if (-not (Test-Python 'import PIL.ImageDraw, PIL._imagingft')) { [void](Install-Package 'pillow<12.2') }
    if (-not (Test-Python 'import tree_sitter')) { [void](Install-Package 'tree-sitter<0.26') }

    # A text file, because Windows can block a new program file. The "goto" ends the script before
    # Python starts, so that Ctrl+C does not ask "Terminate batch job (Y/N)?".
    [IO.File]::WriteAllText($islam, "@goto #end 2>nul || `"%~dp0..\python\python.exe`" -I -X utf8 -m islam_space_orchestrator.cli %*`r`n", [Text.Encoding]::ASCII)

    # A window reads PATH once, when it opens. This copy is for the windows that are open now.
    if (-not $env:ISLAM_NO_PATH -and -not $env:ISLAM_INSTALL_DIR -and ($env:Path -split ';' | ForEach-Object { $_.Trim('"').TrimEnd('\') }) -contains $open) {
        $other = Get-ChildItem -Path "$open\islam.*" -Force -ErrorAction SilentlyContinue | Where-Object { $_.FullName -ne $here -or (Get-Content -Raw -LiteralPath $here) -notmatch 'IslamSpace' }
        if (-not $other) {
            try {
                [IO.File]::WriteAllText($here, "@goto #end 2>nul || `"%LOCALAPPDATA%\Programs\IslamSpace\python\python.exe`" -I -X utf8 -m islam_space_orchestrator.cli %*`r`n", [Text.Encoding]::ASCII)
            } catch { }  # Without it the command works in every new window.
        }
    }

    # An older copy, for example from pip, can come first in the window that is open now.
    $now = (Find-App $env:Path) -in $here, $islam

    if (($env:Path -split ';') -notcontains $bin) { $env:Path = "$bin;$env:Path" }
    if (-not $env:ISLAM_NO_PATH) {
        # Written directly, because the usual way would freeze the variables inside PATH.
        $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $true)
        $old = [string]$key.GetValue('Path', '', 'DoNotExpandEnvironmentNames')
        $others = @($old -split ';' | Where-Object { $_ -and $_.TrimEnd('\') -ne $bin })
        $path = @($bin) + $others -join ';'
        if ($path -ne $old) {
            $key.SetValue('Path', $path, 'ExpandString')
            # Setting and removing any variable tells open programs to read PATH again.
            [Environment]::SetEnvironmentVariable('ISLAM_SPACE_SETUP', '1', 'User')
            [Environment]::SetEnvironmentVariable('ISLAM_SPACE_SETUP', $null, 'User')
        }
        $key.Close()
        # What a new window will find first. A copy installed for all users can hide this one.
        $all = [Environment]::ExpandEnvironmentVariables([Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + $path)
        $first = Find-App $all
        if ($first -and $first -ne $islam -and $first -ne $here) {
            Write-Host "Another copy is also installed and opens first: $first" -ForegroundColor Yellow
            Write-Host 'Remove it with: pip uninstall islam-space-orchestrator' -ForegroundColor Yellow
        }
    }

    Write-Host ''
    Write-Host "Installed. To open it next time$(if (-not $now) { ', open a new window and' } else { ',' }) type:" -ForegroundColor Green
    Write-Host '  islam start'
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
