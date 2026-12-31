. ./sizes.ps1
$folder = New-Item -ItemType Directory './files'
$empty = Get-Size $folder.FullName
[IO.File]::WriteAllText("$($folder.FullName)/a.txt", 'abc')
[IO.File]::WriteAllText("$($folder.FullName)/b.txt", 'defgh')
if ($empty -eq 0 -and (Get-Size $folder.FullName) -eq 8) { 'RIGHT' }
