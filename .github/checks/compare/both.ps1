# Usage: powershell -File .github/checks/compare/both.ps1. Throwaway trial for issue 160, never lands.
# Runs every session of final.ps1 for the Avalonia app and for the WPF app in one step, each from an empty settings
# folder.
$script = "$PSScriptRoot/final.ps1"
$apps = @(@("avalonia", ".publish/Windows/PalworldRandomizer.Desktop.exe"),
    @("wpf", ".publish/Wpf/PalworldRandomizer.Wpf.exe"))
foreach ($session in @("look", "popup", "strip", "window")) {
    foreach ($app in $apps) {
        powershell -NoProfile -ExecutionPolicy Bypass -File $script -Exe $app[1] -Out pictures `
            -Prefix "$($app[0])-$session" -Session $session
        Write-Output "$($app[0]) $session exit code: $LASTEXITCODE"
    }
}
exit 0
