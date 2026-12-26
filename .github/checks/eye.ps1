# Installs once more in a real window, because the eye is only drawn where a person can see it.
$ErrorActionPreference = 'Stop'
$result = "$env:RUNNER_TEMP\eye.txt"
Remove-Item $result -ErrorAction SilentlyContinue
$command = "`$Host.UI.RawUI.WindowTitle = 'eye'; $env:SCRIPT | iex; `"drawn=`$(`$eye.Drawn) problem=`$(`$eye.Problem) size=`$([Console]::WindowWidth)x`$([Console]::WindowHeight)`" | Set-Content '$result'"
$window = Start-Process conhost.exe -PassThru -WindowStyle Hidden -ArgumentList "powershell -NoProfile -ExecutionPolicy ByPass -EncodedCommand $([Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($command)))"
if (-not $window.WaitForExit(300000)) { $window.Kill(); throw 'The installation in a window did not end' }
$said = Get-Content -Raw $result
Write-Host $said
if ($said -notmatch 'drawn=(\d+) problem= size' -or [int]$Matches[1] -lt 20) { throw 'The eye was not drawn' }
& "$env:LOCALAPPDATA\Programs\IslamSpace\bin\islam.cmd" --version
if ($LASTEXITCODE) { throw 'The app does not start after this installation' }
