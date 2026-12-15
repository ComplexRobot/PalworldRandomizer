# Usage: powershell -File .github/checks/compare/compare.ps1 -Exe <executable> -Out <folder> -Prefix <name>
#   [-Positions "name=x,y;..."]
# Throwaway trial for issue 160, never lands. Starts the app with an empty settings folder, sets its window to
# 1280 by 800 at the top left of the screen and takes a picture of the window in nine states and eight checks after
# them, with the pointer drawn where it rests, driving it with the
# mouse and keyboard of Windows. Finds places through UI Automation where it can, else uses the default places below
# or those given in -Positions. Writes <prefix>-<n>-<state>.png and a UI Automation listing per state, a log and the
# app's output and app data folder to the out folder.
param([string]$Exe, [string]$Out, [string]$Prefix, [string]$Positions = "")
$ErrorActionPreference = "Continue"
Add-Type -TypeDefinition (Get-Content -Raw "$PSScriptRoot/native.cs.txt")
Add-Type -AssemblyName System.Windows.Forms, System.Drawing, UIAutomationClient, UIAutomationTypes
[Native]::SetProcessDPIAware() | Out-Null
New-Item -ItemType Directory -Force $Out | Out-Null
$log = Join-Path $Out "$Prefix-log.txt"
function Say([string]$text) { $line = "$(Get-Date -Format HH:mm:ss.fff) $text"; Write-Host $line; Add-Content $log $line }

$places = @{ large = @(640, 182); search = @(640, 117); flag = @(1030, 18); gear = @(1080, 18); firstTab = @(120, 18);
    tabClose = @(290, 18); back = @(24, 93); empty = @(760, 18); status = @(640, 790); handle = @(1121, 18);
    minimize = @(1165, 18); maximize = @(1211, 18); close = @(1257, 18); restoreMaximized = @(1851, 14);
    emptyMaximized = @(760, 14); desktop = @(1600, 900) }
foreach ($pair in ($Positions -split ";" | Where-Object { $_ })) {
    $name, $value = $pair -split "="
    $places[$name] = @($value -split "," | ForEach-Object { [int]$_ })
}

$appData = Join-Path $env:LOCALAPPDATA "Palworld-Randomizer"
Remove-Item -Recurse -Force $appData -ErrorAction SilentlyContinue
Say "Settings folder $appData removed: $(-not (Test-Path $appData))"
$exePath = (Resolve-Path $Exe).Path
$process = Start-Process -FilePath $exePath -WorkingDirectory (Split-Path $exePath) -PassThru `
    -RedirectStandardOutput (Join-Path $Out "$Prefix-stdout.txt") -RedirectStandardError (Join-Path $Out "$Prefix-stderr.txt")
$null = $process.Handle
$window = [IntPtr]::Zero
for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Seconds 1
    $process.Refresh()
    if ($process.HasExited) { Say "The app exited with code $($process.ExitCode) after $i seconds"; break }
    if ($process.MainWindowHandle -ne 0 -and $process.MainWindowTitle -like "*Palworld Randomizer*") {
        $window = $process.MainWindowHandle
        Say "Window '$($process.MainWindowTitle)' after $i seconds"
        break
    }
}
if ($window -eq [IntPtr]::Zero) {
    Say "No window"
    $bounds = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
    $bitmap = New-Object System.Drawing.Bitmap $bounds.Width, $bounds.Height
    [System.Drawing.Graphics]::FromImage($bitmap).CopyFromScreen($bounds.Location, [System.Drawing.Point]::Empty, $bounds.Size)
    $bitmap.Save((Join-Path $Out "$Prefix-0-no-window.png"), [System.Drawing.Imaging.ImageFormat]::Png)
    exit 1
}
Start-Sleep -Seconds 3

function Place-Window {
    [Native]::ShowWindow($window, 9) | Out-Null
    [Native]::SetWindowPos($window, [IntPtr]::Zero, 0, 0, 1280, 800, 0x44) | Out-Null
    Start-Sleep -Milliseconds 500
    $outer = New-Object Native+Rect
    [Native]::GetWindowRect($window, [ref]$outer) | Out-Null
    $frame = [Native]::FrameBounds($window)
    $left = $frame.Left - $outer.Left; $top = $frame.Top - $outer.Top
    $right = $outer.Right - $frame.Right; $bottom = $outer.Bottom - $frame.Bottom
    [Native]::SetWindowPos($window, [IntPtr]::Zero, -$left, -$top, 1280 + $left + $right, 800 + $top + $bottom, 0x44) |
        Out-Null
    Start-Sleep -Milliseconds 500
    $frame = [Native]::FrameBounds($window)
    Say "Window frame $($frame.Left),$($frame.Top) to $($frame.Right),$($frame.Bottom), invisible border $left,$top,$right,$bottom"
}
Place-Window
[Native]::keybd_event(0x12, 0, 0, [IntPtr]::Zero); [Native]::keybd_event(0x12, 0, 2, [IntPtr]::Zero)
[Native]::SetForegroundWindow($window) | Out-Null
Start-Sleep -Seconds 1
Say "Foreground is the app: $([Native]::GetForegroundWindow() -eq $window)"

function IsAlive { $process.Refresh(); if ($process.HasExited) { Say "The app has exited with code $($process.ExitCode)"; return $false }; return $true }

# Lists every UI Automation element of the app's top-level windows with its type, name, id and bounds.
function ListElements {
    $condition = New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::ProcessIdProperty, $process.Id)
    $tops = [System.Windows.Automation.AutomationElement]::RootElement.FindAll(
        [System.Windows.Automation.TreeScope]::Children, $condition)
    foreach ($top in $tops) {
        $top
        foreach ($element in $top.FindAll([System.Windows.Automation.TreeScope]::Descendants,
            [System.Windows.Automation.Condition]::TrueCondition)) { $element }
    }
}

function DescribeElement($element) {
    $current = $element.Current
    $rect = $current.BoundingRectangle
    "{0}`t'{1}'`tid={2}`tclass={3}`tat {4:0},{5:0} size {6:0}x{7:0}`tenabled={8}" -f
        $current.ControlType.ProgrammaticName, $current.Name, $current.AutomationId, $current.ClassName, $rect.X, $rect.Y,
        $rect.Width, $rect.Height, $current.IsEnabled
}

function CursorPlace { $point = New-Object Native+Point; [Native]::GetCursorPos([ref]$point) | Out-Null; return $point }

function TakeShot([int]$number, [string]$state, [switch]$WholeScreen) {
    $alive = IsAlive
    if ($WholeScreen -or -not $alive -or [Native]::IsZoomed($window) -or [Native]::IsIconic($window)) {
        $bounds = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
    } else {
        $frame = [Native]::FrameBounds($window)
        $bounds = New-Object System.Drawing.Rectangle $frame.Left, $frame.Top, ($frame.Right - $frame.Left),
            ($frame.Bottom - $frame.Top)
    }
    $path = Join-Path $Out "$Prefix-$number-$state.png"
    $bitmap = New-Object System.Drawing.Bitmap $bounds.Width, $bounds.Height
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $graphics.CopyFromScreen($bounds.Location, [System.Drawing.Point]::Empty, $bounds.Size)
    $cursor = CursorPlace
    [System.Windows.Forms.Cursors]::Arrow.Draw($graphics, (New-Object System.Drawing.Rectangle ($cursor.X - $bounds.X),
        ($cursor.Y - $bounds.Y), 32, 32))
    $bitmap.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    Say "Picture $number $state of $bounds, pointer at $($cursor.X),$($cursor.Y), foreground app $([Native]::GetForegroundWindow() -eq $window)"
    if ($alive) {
        try { ListElements | ForEach-Object { try { DescribeElement $_ } catch { "unreadable element: $_" } } | Set-Content (Join-Path $Out "$Prefix-$number-$state.txt") }
        catch { Say "UI Automation listing failed: $_" }
    }
}

function ScreenColor([int]$x, [int]$y) {
    $bitmap = New-Object System.Drawing.Bitmap 1, 1
    [System.Drawing.Graphics]::FromImage($bitmap).CopyFromScreen($x, $y, 0, 0, (New-Object System.Drawing.Size 1, 1))
    return $bitmap.GetPixel(0, 0).Name
}

# Returns the center of the first element that the filter takes, by UI Automation, else the named default place.
function FindPlace([string]$name, [scriptblock]$filter, [switch]$Last) {
    try {
        $all = @(ListElements | Where-Object { $rect = $_.Current.BoundingRectangle; -not $rect.IsEmpty -and
            -not [double]::IsInfinity($rect.X) -and (& $filter $_.Current $rect) } |
            Sort-Object { $_.Current.BoundingRectangle.X }, { $_.Current.BoundingRectangle.Y })
        if ($all.Count -gt 0) {
            $found = if ($Last) { $all[-1] } else { $all[0] }
            $rect = $found.Current.BoundingRectangle
            $point = @([int]($rect.X + $rect.Width / 2), [int]($rect.Y + $rect.Height / 2))
            Say "Found $name by UI Automation at ${point}: $(DescribeElement $found)"
            return $point
        }
    } catch { Say "UI Automation search for $name failed: $_" }
    Say "Using the default place of $name at $($places[$name])"
    return $places[$name]
}

$screen = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
function MoveTo([int]$x, [int]$y) {
    [Native]::SetCursorPos($x, $y) | Out-Null
    [Native]::mouse_event(0x8001, [int]($x * 65535 / ($screen.Width - 1)), [int]($y * 65535 / ($screen.Height - 1)), 0,
        [IntPtr]::Zero)
}
# Moves the pointer in steps from where it is to the point, as a hand would.
function SlideTo([int]$x, [int]$y, [int]$steps = 15) {
    $start = CursorPlace
    for ($step = 1; $step -le $steps; $step++) {
        MoveTo ([int]($start.X + ($x - $start.X) * $step / $steps)) ([int]($start.Y + ($y - $start.Y) * $step / $steps))
        Start-Sleep -Milliseconds 25
    }
}
function PressButton([int]$flag) { [Native]::mouse_event($flag, 0, 0, 0, [IntPtr]::Zero) }
function ClickAt($point) { SlideTo $point[0] $point[1]; Start-Sleep -Milliseconds 150; PressButton 2; Start-Sleep -Milliseconds 80; PressButton 4 }
function RightClickAt($point) { SlideTo $point[0] $point[1]; Start-Sleep -Milliseconds 150; PressButton 8; Start-Sleep -Milliseconds 80; PressButton 0x10 }
function DoubleClickAt($point) { SlideTo $point[0] $point[1]; Start-Sleep -Milliseconds 300; PressButton 2; PressButton 4; Start-Sleep -Milliseconds 60; PressButton 2; PressButton 4 }
function PressKey([byte]$key) { [Native]::keybd_event($key, 0, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds 40; [Native]::keybd_event($key, 0, 2, [IntPtr]::Zero); Start-Sleep -Milliseconds 60 }
function Activate { [Native]::keybd_event(0x12, 0, 0, [IntPtr]::Zero); [Native]::keybd_event(0x12, 0, 2, [IntPtr]::Zero); [Native]::SetForegroundWindow($window) | Out-Null; Start-Sleep -Milliseconds 500 }

$button = [System.Windows.Automation.ControlType]::Button
$largeFilter = { param($current, $rect) $current.ControlType -eq $button -and $rect.Width -ge 300 -and $rect.Y -ge 80 }
$flagFilter = { param($current, $rect) $current.ControlType -eq [System.Windows.Automation.ControlType]::Image -and
    $rect.Width -ge 19 -and $rect.Width -le 23 -and $rect.Height -ge 13 -and $rect.Height -le 17 -and $rect.Y -lt 36 }

MoveTo $places.status[0] $places.status[1]
Start-Sleep -Milliseconds 500
TakeShot 1 "start"

$large = FindPlace "large" $largeFilter
$probe = @(($large[0] + 330), $large[1])
$before = ScreenColor $probe[0] $probe[1]
SlideTo $large[0] $large[1]
Start-Sleep -Milliseconds 1500
Say "Hover color at $probe before $before, after $(ScreenColor $probe[0] $probe[1])"
TakeShot 2 "hover"

$search = FindPlace "search" { param($current, $rect) $current.ControlType -eq [System.Windows.Automation.ControlType]::Edit -and $rect.Y -ge 60 }
ClickAt $search
Start-Sleep -Milliseconds 500
foreach ($letter in "EDIT".ToCharArray()) { PressKey ([byte][char]$letter) }
Start-Sleep -Milliseconds 1000
TakeShot 3 "search"
1..4 | ForEach-Object { PressKey 0x08 }
Start-Sleep -Milliseconds 500

$flag = FindPlace "flag" $flagFilter
ClickAt $flag
Start-Sleep -Milliseconds 1500
TakeShot 4 "language"
PressKey 0x1B
Start-Sleep -Milliseconds 700

[Native]::keybd_event(0x11, 0, 0, [IntPtr]::Zero); PressKey 0x54; [Native]::keybd_event(0x11, 0, 2, [IntPtr]::Zero)
Start-Sleep -Milliseconds 1000
Say "Second tab opened with Ctrl+T"
ClickAt $places.firstTab
Start-Sleep -Milliseconds 300
SlideTo $places.status[0] $places.status[1]
Start-Sleep -Milliseconds 700
TakeShot 5 "tabs"

$large = FindPlace "large" $largeFilter
ClickAt $large
Start-Sleep -Milliseconds 1500
SlideTo $places.status[0] $places.status[1]
Start-Sleep -Milliseconds 500
TakeShot 6 "page"

$back = FindPlace "back" { param($current, $rect) $current.ControlType -eq $button -and $rect.X -lt 80 -and $rect.Y -gt 60 -and $rect.Y -lt 140 }
RightClickAt $back
Start-Sleep -Milliseconds 1500
TakeShot 7 "history"
PressKey 0x1B
Start-Sleep -Milliseconds 700

$tabClose = FindPlace "tabClose" { param($current, $rect) $current.ControlType -eq $button -and $rect.Y -lt 36 -and $rect.Width -le 26 -and $rect.X -gt 60 }
$dragTo = [int]($places.firstTab[0] + ($tabClose[0] + 12 - 40) / 2)
Say "Dragging the first tab from $($places.firstTab[0]) to $dragTo"
SlideTo $places.firstTab[0] $places.firstTab[1]
Start-Sleep -Milliseconds 300
PressButton 2
SlideTo $dragTo $places.firstTab[1] 20
Start-Sleep -Milliseconds 700
TakeShot 8 "drag"
PressButton 4
Start-Sleep -Milliseconds 1000

$flag = FindPlace "flag" $flagFilter
$empty = @(($flag[0] - 150), 18)
Say "Empty strip place at $empty"
DoubleClickAt $empty
Start-Sleep -Milliseconds 2000
Say "Maximized by strip double-click: $([Native]::IsZoomed($window))"
TakeShot 9 "maximized"

DoubleClickAt $places.emptyMaximized
Start-Sleep -Milliseconds 2000
Say "Maximized after a second strip double-click: $([Native]::IsZoomed($window))"
TakeShot 10 "strip-restored" -WholeScreen
Place-Window

$gear = FindPlace "gear" { param($current, $rect) $current.ControlType -eq $button -and $rect.Y -lt 36 -and $rect.X -gt ($flag[0] + 15) -and $rect.Width -le 50 }
ClickAt $gear
Start-Sleep -Milliseconds 1500
SlideTo $places.status[0] $places.status[1]
Start-Sleep -Milliseconds 500
TakeShot 11 "settings"

SlideTo $places.close[0] $places.close[1]
Start-Sleep -Milliseconds 1500
TakeShot 12 "close-hover"
SlideTo $places.handle[0] $places.handle[1]
Start-Sleep -Milliseconds 1500
TakeShot 13 "handle-hover"

ClickAt $places.maximize
Start-Sleep -Milliseconds 2000
Say "Maximized by the maximize button: $([Native]::IsZoomed($window))"
TakeShot 14 "caption-maximized"
ClickAt $places.restoreMaximized
Start-Sleep -Milliseconds 2000
Say "Maximized after the restore button: $([Native]::IsZoomed($window))"
TakeShot 15 "caption-restored" -WholeScreen
Place-Window

ClickAt $places.minimize
Start-Sleep -Milliseconds 2000
Say "Minimized by the minimize button: $([Native]::IsIconic($window))"
TakeShot 16 "minimized" -WholeScreen
[Native]::ShowWindow($window, 9) | Out-Null
Start-Sleep -Milliseconds 800
Activate
Place-Window

SlideTo $places.handle[0] $places.handle[1]
Start-Sleep -Milliseconds 300
PressButton 2
SlideTo ($places.handle[0] + 200) ($places.handle[1] + 120) 20
Start-Sleep -Milliseconds 700
$frame = [Native]::FrameBounds($window)
Say "Window frame while the move handle is held: $($frame.Left),$($frame.Top) to $($frame.Right),$($frame.Bottom)"
TakeShot 17 "move-handle" -WholeScreen
PressButton 4
Start-Sleep -Milliseconds 500
Place-Window

ClickAt $places.desktop
Start-Sleep -Milliseconds 1500
Say "After a click on the desktop the app is foreground: $([Native]::GetForegroundWindow() -eq $window)"
TakeShot 18 "inactive"

if (IsAlive) { Say "The app still runs at the end"; Stop-Process -Id $process.Id -Force }
Start-Sleep -Seconds 1
Copy-Item -Recurse -Force $appData (Join-Path $Out "$Prefix-appdata") -ErrorAction SilentlyContinue
exit 0
