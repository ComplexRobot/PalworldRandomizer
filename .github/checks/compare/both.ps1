# Usage: powershell -File .github/checks/compare/both.ps1. Throwaway trial for issue 160, never lands.
# Runs the tab click sessions of tabproof.ps1 for the Avalonia app and then for the WPF app in one step, each session
# from an empty settings folder.
$script = "$PSScriptRoot/tabproof.ps1"
$apps = @(@("avalonia", ".publish/Windows/PalworldRandomizer.Desktop.exe"),
    @("wpf", ".publish/Wpf/PalworldRandomizer.Windows.exe"))
$sessions = @("plain-1", "popup-before-1", "popup-after-1", "plus-1", "search-1", "plain-2", "popup-before-2", "search-2")
foreach ($app in $apps) {
    foreach ($session in $sessions) {
        $variant = $session.Substring(0, $session.LastIndexOf("-"))
        $arguments = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", $script, "-Exe", $app[1], "-Out", "pictures",
            "-Prefix", "$($app[0])-$session", "-Variant", $variant)
        if ($session -eq "plain-1") { $arguments += "-Dwell" }
        powershell @arguments
        Write-Output "$($app[0]) $session exit code: $LASTEXITCODE"
    }
}
exit 0
