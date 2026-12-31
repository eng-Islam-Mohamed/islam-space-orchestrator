# Returns the total size in bytes of the files in a folder. 0 for an empty folder.
function Get-Size([string]$Path) {
    $total = 0
    foreach ($file in Get-ChildItem -LiteralPath $Path -File) {
        $total += $file.Length
    }
    return $total
}
