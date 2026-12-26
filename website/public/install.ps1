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
# ISLAM_NO_MOTION=1      shows the steps as plain text, without the moving eye
# ISLAM_INSTALL_DIR      another folder
# ISLAM_PACKAGE          another package or file than the published one, for tests

# The red eye that opens while the app installs. It runs beside the installation and only draws.
# Where it cannot be shown, or when it fails, the steps appear as plain text and nothing else changes.
$eye = [hashtable]::Synchronized(@{ Step = 1; Stop = $false; Job = $null; Drawn = 0; Problem = '' })

$drawing = {
    param($eye)
    $e = [char]27; $half = [string][char]0x2580; $low = [string][char]0x2584
    $says = '', 'Something is sleeping in here.', 'It has heard you.', 'It is opening its eye.', 'It is opening its eye.'
    $names = '', 'Python', 'The app and its libraries', 'Checking', 'Checking'
    # Where each step begins on the bar, and how many seconds it usually takes.
    $from = 0, 0.0, 0.25, 0.9, 1.0, 1.0; $usual = 1, 15.0, 40.0, 5.0, 1.0
    $shades = 32
    $stops = @(@(0, 3, 1, 3), @(45, 44, 2, 8), @(95, 118, 4, 12), @(150, 208, 18, 14), @(195, 255, 92, 22), @(228, 255, 186, 74), @(255, 255, 246, 220))
    $rgb = New-Object 'string[]' $shades
    for ($i = 0; $i -lt $shades; $i++) {
        $v = $i * 255 / ($shades - 1); $k = 0
        while ($k -lt 5 -and $v -gt $stops[$k + 1][0]) { $k++ }
        $f = ($v - $stops[$k][0]) / ($stops[$k + 1][0] - $stops[$k][0])
        $rgb[$i] = (1..3 | ForEach-Object { [int]($stops[$k][$_] + ($stops[$k + 1][$_] - $stops[$k][$_]) * $f) }) -join ';'
    }
    $pair = New-Object 'string[]' ($shades * $shades)
    for ($i = 0; $i -lt $shades; $i++) { for ($j = 0; $j -lt $shades; $j++) { $pair[$i * $shades + $j] = "$e[38;2;$($rgb[$i]);48;2;$($rgb[$j])m$half" } }
    $random = New-Object Random 5
    $ring = New-Object 'double[]' 256
    foreach ($turns in 13, 41, 88) {
        $knots = New-Object 'double[]' $turns
        for ($i = 0; $i -lt $turns; $i++) { $knots[$i] = $random.NextDouble() }
        for ($i = 0; $i -lt 256; $i++) { $p = $i * $turns / 256; $k = [int][Math]::Floor($p); $f = $p - $k; $ring[$i] += ($knots[$k] * (1 - $f) + $knots[($k + 1) % $turns] * $f) / 3 }
    }
    try {
        [Threading.Thread]::CurrentThread.Priority = 'BelowNormal'
        $Host.UI.Write("$e[?1049h$e[?25l")
        $clock = [Diagnostics.Stopwatch]::StartNew()
        $scale = 1.0; $open = 0.0; $bar = 0.0; $step = 0; $began = 0.0; $past = 0.0; $cols = 0; $rows = 0; $pace = 0.0
        while (-not $eye.Stop) {
            $start = $clock.ElapsedMilliseconds; $t = $start / 1000
            if ($cols -ne [Console]::WindowWidth -or $rows -ne [Console]::WindowHeight) {
                # Everything that depends on the size of the window is worked out once.
                $cols = [Console]::WindowWidth; $rows = [Console]::WindowHeight
                $high = [Math]::Max(5.0, [Math]::Min(18.0, [Math]::Min(($rows - 11) / 1.15, $cols * 0.155)) * $scale)
                $long = $high * 2.6; $round = $high * 0.98
                $wide = [int][Math]::Min($cols - 2, 2 * $long + 14); $deep = 2 * [int]($high + 3)
                $cx = $wide / 2 - 0.5; $cy = $deep / 2 - 0.5
                $left = [int][Math]::Floor(($cols - $wide) / 2) + 1; $first = [int][Math]::Max(1.0, ($rows - $deep / 2 - 9) / 2)
                $box = 2 * [int][Math]::Ceiling($round) + 1; $mid = ($box - 1) / 2
                $iris = New-Object 'double[]' ($box * $box)
                for ($y = 0; $y -lt $box; $y++) {
                    for ($x = 0; $x -lt $box; $x++) {
                        $dx = $x - $mid; $dy = $y - $mid; $part = [Math]::Sqrt($dx * $dx + $dy * $dy) / $round
                        if ($part -ge 1) { $iris[$y * $box + $x] = -1; continue }
                        $turn = [int](([Math]::Atan2($dy, $dx) / 6.28319 + 0.5) * 255)
                        $v = 262 - 150 * $part + ($ring[($turn + [int]($part * 6)) -band 255] - 0.5) * 230 * (0.35 + $part * (1 - $part) * 3)
                        if ($part -gt 0.84) { $v *= 0.16 + 0.84 * (1 - $part) / 0.16 }
                        $bend = 1 - [Math]::Pow($dy / ($round * 0.9), 2)
                        if ($bend -gt 0) {
                            $edge = [Math]::Abs($dx) - $round * 0.15 * $bend
                            if ($edge -lt 0) { $v = 0 } elseif ($edge -lt 1.3) { $v += (255 - $v) * (1.3 - $edge) / 1.3 }
                        }
                        $gx = $dx + $round * 0.36; $gy = $dy + $round * 0.42
                        if ($gx * $gx + $gy * $gy * 1.6 -lt $round * $round * 0.017) { $v = 255 }
                        $iris[$y * $box + $x] = [Math]::Max(0.0, [Math]::Min(255.0, $v))
                    }
                }
                $bow = New-Object 'double[]' $wide; $fade = New-Object 'double[]' $wide; $thin = New-Object 'double[]' $wide
                for ($x = 0; $x -lt $wide; $x++) {
                    $u = [Math]::Abs(($x - $cx) / $long)
                    if ($u -lt 1) { $bow[$x] = [Math]::Pow(1 - $u * $u, 1.38); $fade[$x] = 1; $thin[$x] = 1 - 0.45 * $u }
                    else { $fade[$x] = [Math]::Pow([Math]::Max(0.0, 1 - ($u - 1) * $long / 6), 2); $thin[$x] = 0.55 }
                }
                $glow = New-Object 'double[]' 400; $rim = New-Object 'double[]' 400
                for ($i = 0; $i -lt 400; $i++) { $glow[$i] = [Math]::Exp(-$i / 4 / ($high * 0.2)); $rim[$i] = [Math]::Exp(-$i / 4 / 0.9) }
                $map = New-Object 'int[]' ($wide * $deep)
                $text = New-Object Text.StringBuilder 60000
                $Host.UI.Write("$e[48;2;$($rgb[0])m$e[2J")
            }
            if ($step -ne $eye.Step) { $step = $eye.Step; $began = $t }
            $in = $t - $began; $pass = [Math]::Min(0.3, $t - $past); $past = $t

            # How far the lids are open, where the eye looks, and how strongly it burns.
            $breath = 0.5 + 0.5 * [Math]::Sin($t * 2.1); $look = 0.0; $power = 0.8 + 0.2 * $breath
            if ($step -eq 1) {
                $goal = 0.0; $power = 0.35 + 0.45 * $breath
                $twitch = $in % 6.5; if ($twitch -gt 5.1) { $goal = 0.13 * [Math]::Sin(($twitch - 5.1) / 1.4 * 3.14159) }    # It twitches in its sleep.
            } elseif ($step -eq 2) {
                $goal = 0.44 * (1 - [Math]::Exp(-$in / 5)) + 0.03 * $breath
                $turn = [Math]::Floor($in / 2.3); $go = [Math]::Min(1.0, ($in / 2.3 - $turn) / 0.18); $go = $go * $go * (3 - 2 * $go)
                $spots = 0.0, 0.0, -1.0, 1.0, 0.0, 0.7, -0.6
                $look = $spots[$turn % 7] + ($spots[($turn + 1) % 7] - $spots[$turn % 7]) * $go
            } else { $goal = 0.95 }
            $open += ($goal - $open) * [Math]::Min(1.0, $pass * 4.5)
            $lids = $open
            if ($step -eq 2 -and ($in % 5.3) -gt 5.0) { $lids *= 1 - [Math]::Sin((($in % 5.3) - 5.0) / 0.3 * 3.14159) }
            if ($step -ge 4) {
                # Installed. It looks at you, and shuts: the app opens next.
                if ($in -gt 1.7) { $lids *= [Math]::Max(0.0, 1 - ($in - 1.7) / 0.25) }
                if ($in -gt 2.0) { $power *= [Math]::Max(0.0, 1 - ($in - 2.0) / 0.5) }
                if ($in -gt 2.6) { break }
            }
            $goal = $from[$step] + ($from[$step + 1] - $from[$step]) * (1 - [Math]::Exp(-$in / $usual[$step]))
            $bar += ($goal - $bar) * [Math]::Min(1.0, $pass * 3)

            $ix = [int]($cx + $look * $long * 0.34 - $mid); $iy = [int]($cy - $mid)
            for ($x = 0; $x -lt $wide; $x++) {
                $up = $cy - $high * $lids * $bow[$x] - 0.3; $down = $cy + $high * 0.9 * $lids * $bow[$x] + 0.3
                $f = $fade[$x] * $power; $hot = 215 * $thin[$x]; $i = $x; $qx = $x - $ix; $cover = $qx -ge 0 -and $qx -lt $box
                for ($y = 0; $y -lt $deep; $y++) {
                    if ($y -gt $up -and $y -lt $down) {
                        $v = -1
                        if ($cover) { $qy = $y - $iy; if ($qy -ge 0 -and $qy -lt $box) { $v = $iris[$qy * $box + $qx] } }
                        if ($v -lt 0) { $v = 36 }
                        $d = $y - $up; $d2 = $down - $y; if ($d2 -lt $d) { $d = $d2 }
                        if ($d -lt 4) { $v = $v * (0.3 + 0.175 * $d) + $hot * $rim[[int]($d * 4)] }
                    } else {
                        $d = if ($y -le $up) { $up - $y } else { $y - $down }
                        $k = [int]($d * 4)
                        $v = (105 * $glow[$k] + $hot * $rim[$k]) * $f
                    }
                    $k = [int]($v * 0.1215686); if ($k -gt 31) { $k = 31 }
                    $map[$i] = $k; $i += $wide
                }
            }
            [void]$text.Clear(); [void]$text.Append("$e[?2026h")
            for ($r = 0; $r -lt $deep; $r += 2) {
                [void]$text.Append("$e[$($first + $r / 2);${left}H"); $a = $r * $wide; $last = -1
                for ($x = 0; $x -lt $wide; $x++) {
                    $k = $map[$a] * $shades + $map[$a + $wide]; $a++
                    if ($k -eq $last) { [void]$text.Append($half) } else { [void]$text.Append($pair[$k]); $last = $k }
                }
            }
            # What it feels like, how far it is, and what really happens now.
            $row = $first + $deep / 2 + 1
            $line = $says[$step]; $line = $line.Substring(0, [int][Math]::Min($line.Length, $(if ($step -eq 4) { 99 } else { $in * 26 }))).PadRight($line.Length)
            $width = [int][Math]::Min(48, $cols - 6); $done = [int]($width * [Math]::Min(1.0, $bar)); if ($step -eq 4 -and $in -gt 0.8) { $done = $width }
            foreach ($words in @($row, $line, '255;186;74'), @(($row + 4), "$([Math]::Min(3, $step)) of 3   $($names[$step])", '200;150;140'),
                               @(($row + 6), 'Installing Islam Space Orchestrator. This takes a minute or two.', '112;70;68')) {
                if ($words[1].Length -lt $cols) {
                    [void]$text.Append("$e[0;48;2;$($rgb[0])m$e[$($words[0]);1H$e[2K$e[$($words[0]);$([int][Math]::Floor(($cols - $words[1].Length) / 2) + 1)H$e[38;2;$($words[2])m$($words[1])")
                }
            }
            [void]$text.Append("$e[$($row + 2);$([int][Math]::Floor(($cols - $width) / 2) + 1)H$e[38;2;214;26;20m$($low * $done)$e[38;2;52;12;18m$($low * ($width - $done))$e[?2026l")
            $Host.UI.Write($text.ToString()); $eye.Drawn++

            # The installation comes first: the eye never takes more than half of one processor core.
            $took = $clock.ElapsedMilliseconds - $start
            $pace += ($took - $pace) * 0.05
            if ($pace -gt 110 -and $scale -eq 1.0) { $scale = 0.6; $cols = 0; $pace = 0.0 }    # A smaller eye for a slow computer.
            Start-Sleep -Milliseconds ([int][Math]::Max(40 - $took, [Math]::Min($took, 400)))
        }
    }
    catch { $eye.Problem = "$_" }
    finally { $Host.UI.Write("$e[0m$e[?25h$e[?1049l") }
}

function Open-Eye {
    try {
        if ($env:ISLAM_NO_MOTION -or $env:NO_COLOR -or $Host.Name -ne 'ConsoleHost' -or -not $Host.UI.SupportsVirtualTerminal) { return }
        if ([Console]::IsOutputRedirected -or [Console]::WindowWidth -lt 60 -or [Console]::WindowHeight -lt 20) { return }
        $eye.Shell = [PowerShell]::Create()
        $eye.Shell.Runspace = [RunspaceFactory]::CreateRunspace($Host)
        $eye.Shell.Runspace.Open()
        [void]$eye.Shell.AddScript($drawing.ToString()).AddArgument($eye)
        $eye.Job = $eye.Shell.BeginInvoke()
    } catch { $eye.Job = $null; $eye.Problem = "$_" }
}

# Closes the eye and gives the window back. After an installation it first opens fully.
function Close-Eye([switch]$installed) {
    if (-not $eye.Job) { return }
    if ($installed) { $eye.Step = 4; [void]$eye.Job.AsyncWaitHandle.WaitOne(6000) }
    $eye.Stop = $true
    [void]$eye.Job.AsyncWaitHandle.WaitOne(3000)
    $eye.Job = $null
}

function Show-Step([int]$number, [string]$name) {
    if ($eye.Job -and $eye.Job.IsCompleted) { $eye.Job = $null }
    $eye.Step = $number
    if (-not $eye.Job) { Write-Host "  $number of 3  $name" }
}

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

    # Runs the private Python. While the eye is open its words are kept, and shown when something goes wrong.
    $said = New-Object Collections.Generic.List[string]
    function Invoke-Python {
        if (-not $eye.Job) { & $python @args | Out-Host; return }
        $ErrorActionPreference = 'Continue'
        & $python @args 2>&1 | ForEach-Object { $said.Add("$_") }
    }
    function Show-Reason {
        Close-Eye
        $said | Out-Host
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
        try { Invoke-Python -I -c 'import ssl, sqlite3, ctypes' }
        catch { throw "Windows did not let Python start: $($_.Exception.Message)" }
        if ($LASTEXITCODE -ne 0) { throw ('Windows did not let Python start. Error 0x{0:x8}.' -f $LASTEXITCODE) }
    }

    # The copy of the app that opens with these folders in PATH.
    function Find-App([string]$path) {
        $path -split ';' | Where-Object { $_ } | ForEach-Object { $folder = $_.Trim('"').TrimEnd('\'); "$folder\islam.exe", "$folder\islam.cmd" } | Where-Object { [IO.File]::Exists($_) } | Select-Object -First 1
    }

    function Install-Package([string[]]$names) {
        Invoke-Python -I -m pip --isolated install --quiet --no-cache-dir --disable-pip-version-check --no-warn-script-location --retries 5 --upgrade --only-binary :all: @names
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
    Open-Eye

    $works = 'import islam_space_orchestrator.cli, islam_space_orchestrator.api, islam_space_orchestrator.server, islam_space_orchestrator.terminal'
    $fresh = $false
    for ($try = 1; ; $try++) {
        if (-not (Test-Python "import ssl, pip; sys.exit(sys.version.split()[0] != '$version')")) {
            Show-Step 1 'Python'
            Install-Python
            $fresh = $true
        }
        Show-Step 2 'The app and its libraries'
        $installed = Install-Package $package
        if ($installed -and (Test-Python $works)) { break }
        # A damaged copy is replaced once. A new copy that fails would fail again.
        if ($fresh) {
            Show-Reason
            if (-not $installed) { throw "The app could not be installed. The reason is above. Check your internet connection, then run the same command again." }
            & $python -I -c $works | Out-Host
            throw 'The app was installed, but it does not start. The reason is above.'
        }
        Remove-Item -LiteralPath $private -Recurse -Force
    }

    Show-Step 3 'Checking'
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
    $other = ''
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
        if ($first -and $first -ne $islam -and $first -ne $here) { $other = $first }
    }

    Close-Eye -installed
    if ($other) {
        Write-Host "Another copy is also installed and opens first: $other" -ForegroundColor Yellow
        Write-Host 'Remove it with: pip uninstall islam-space-orchestrator' -ForegroundColor Yellow
    }
    Write-Host ''
    Write-Host "Installed. To open it next time$(if (-not $now) { ', open a new window and' } else { ',' }) type:" -ForegroundColor Green
    Write-Host '  islam start'
    Write-Host ''
    if (-not $env:ISLAM_NO_OPEN -and -not [Console]::IsInputRedirected -and -not [Console]::IsOutputRedirected) { & $islam space orchestrator }
}

try { Install-IslamSpace }
catch {
    Close-Eye
    Write-Host ''
    Write-Host $_.Exception.Message -ForegroundColor Red
    # A person needs only the message. A script that runs this needs the failure too.
    if ([Console]::IsOutputRedirected) { throw }
}
finally { Close-Eye }
