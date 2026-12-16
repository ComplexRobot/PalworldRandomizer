# Usage: powershell -File .github/checks/compare/screen.ps1. Throwaway trial for issue 160, never lands.
# Makes the runner's screen large enough for a 1280 by 800 window and prints the size it got.
Add-Type -TypeDefinition (Get-Content -Raw "$PSScriptRoot/native.cs.txt")
Add-Type -AssemblyName System.Windows.Forms
[Native]::SetProcessDPIAware() | Out-Null
Write-Output "Screen before: $([System.Windows.Forms.Screen]::PrimaryScreen.Bounds)"
foreach ($size in @(@(1920, 1080), @(1600, 900), @(1440, 900), @(1280, 1024), @(1280, 960))) {
    $result = [Native]::SetScreen($size[0], $size[1])
    Write-Output "ChangeDisplaySettings $($size[0])x$($size[1]) returned $result"
    if ($result -eq 0) { break }
}
Start-Sleep -Seconds 2
Write-Output "Screen after: $([System.Windows.Forms.Screen]::PrimaryScreen.Bounds)"
