# Usage: powershell -File .github/checks/compare/both.ps1. Throwaway trial for issue 160, never lands.
# Runs the sessions of focusproof.ps1 for the current Avalonia app, the current WPF app and the Avalonia app of the
# baseline commit in one step, each session from an empty settings folder.
$script = "$PSScriptRoot/focusproof.ps1"
$apps = @(@("avalonia", ".publish/Windows/PalworldRandomizer.Desktop.exe"),
    @("wpf", ".publish/Wpf/PalworldRandomizer.Windows.exe"),
    @("baseline", "baseline/.publish/Windows/PalworldRandomizer.Desktop.exe"))
foreach ($app in $apps) {
    foreach ($variant in @("flag-twice", "escape", "keyboard", "meta")) {
        powershell -NoProfile -ExecutionPolicy Bypass -File $script -Exe $app[1] -Out pictures `
            -Prefix "$($app[0])-$variant" -Variant $variant
        Write-Output "$($app[0]) $variant exit code: $LASTEXITCODE"
    }
}
exit 0
