# Test machines only. Turns on Microsoft's own Smart App Control policy, which blocks unsigned program files.
$ErrorActionPreference = 'Stop'
$file = "$env:RUNNER_TEMP\protection.xml"
[xml]$policy = Get-Content C:\Windows\schemas\CodeIntegrity\ExamplePolicies\SmartAppControl.xml
# Without this option the policy also works on a server.
$policy.SiPolicy.Rules.Rule | Where-Object { $_.Option -eq 'Enabled:Conditional Windows Lockdown Policy' } | ForEach-Object { [void]$policy.SiPolicy.Rules.RemoveChild($_) }
$policy.Save($file)
$id = (Set-CIPolicyIdInfo -FilePath $file -ResetPolicyID) -replace '.*(\{.*\}).*', '$1'
[void](ConvertFrom-CIPolicy -XmlFilePath $file -BinaryFilePath "$env:RUNNER_TEMP\$id.cip")
appidtel.exe start -mionly | Out-Null
CiTool.exe --update-policy "$env:RUNNER_TEMP\$id.cip" --json | Out-Null
Start-Sleep 3
$active = (CiTool.exe -lp --json | ConvertFrom-Json).Policies | Where-Object { $_.PolicyID -eq $id.Trim('{}') }
if (-not $active.IsEnforced) { throw 'The protection is not on' }
# Proof: an unsigned program must not start.
$message = 'It started'
try { & "$env:RUNNER_TEMP\unsigned.exe" } catch { $message = $_.Exception.Message }
if ($message -notmatch 'Application Control') { throw "An unsigned program was not blocked: $message" }
"Smart App Control is on. $message"
