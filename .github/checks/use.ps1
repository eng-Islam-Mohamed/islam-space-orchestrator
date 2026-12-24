# Uses the installed app like a person who opens a new window.
param([string]$Work = "$env:RUNNER_TEMP\my project")
$ErrorActionPreference = 'Stop'
function Assert($ok, $message) { if (-not $ok) { throw $message } }
$env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
$root = "$env:LOCALAPPDATA\Programs\IslamSpace"
Assert ((Get-Command islam).Source -eq "$root\bin\islam.cmd") "Another copy opens first: $((Get-Command islam).Source)"

New-Item -ItemType Directory -Force $Work | Out-Null
Set-Content "$Work\json.py" 'value = 3'
Set-Content "$Work\a.js" 'export function total(items) { return items.length }'
Set-Content "$Work\b.ts" 'export const add = (a: number) => a + 1;'
Set-Content "$Work\C.java" 'class C { int size() { return 1; } }'
Set-Content "$Work\d.c" 'int main(void) { return 0; }'
Set-Location $Work
cmd /d /c "islam space orchestrator run --repo . --gate"
Assert ($LASTEXITCODE -eq 0) 'The analysis failed'
cmd /d /c "islam space orchestrator run --repo missing 2>nul"
Assert ($LASTEXITCODE -eq 1) "A mistake must give exit code 1, not $LASTEXITCODE"

$status = (islam status) -join ' '
Assert ($status -match 'not signed in' -and $status -match 'islam start') "The status is wrong: $status"
cmd /d /c "islam start missing 2>nul"
Assert ($LASTEXITCODE -eq 1) "Opening a missing folder must give exit code 1, not $LASTEXITCODE"
islam stop
Assert ($LASTEXITCODE -eq 0) 'Stopping nothing must not be an error'

islam server start --port 8790
Assert ($LASTEXITCODE -eq 0) 'The browser version did not start'
try { Assert ((Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8790/).Content -match 'Islam Space') 'The page is empty' }
finally { islam stop }
& "$root\python\python.exe" -I "$PSScriptRoot\console.py"
Assert ($LASTEXITCODE -eq 0) 'The console did not open'
