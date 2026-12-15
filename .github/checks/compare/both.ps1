# Usage: powershell -File .github/checks/compare/both.ps1. Throwaway trial for issue 160, never lands.
# Takes the pictures of the Avalonia app and then of the WPF app in one step, each from an empty settings folder.
$script = "$PSScriptRoot/compare.ps1"
powershell -NoProfile -ExecutionPolicy Bypass -File $script -Exe .publish/Windows/PalworldRandomizer.Desktop.exe `
    -Out pictures -Prefix avalonia
Write-Output "Avalonia script exit code: $LASTEXITCODE"
powershell -NoProfile -ExecutionPolicy Bypass -File $script -Exe .publish/Wpf/PalworldRandomizer.Windows.exe `
    -Out pictures -Prefix wpf
Write-Output "WPF script exit code: $LASTEXITCODE"
exit 0
