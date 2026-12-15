# Usage: powershell -File .github/checks/compare/focusproof.ps1 -Exe <executable> -Out <folder> -Prefix <name>
#   -Variant <flag-twice, escape, keyboard or meta>
# Throwaway trial for issue 160, never lands. Starts the app with an empty settings folder and checks one thing about
# the language list or the shortcuts, logging whether the list is open, which element has the keyboard focus and the
# tab titles, with a picture before and after each action.
param([string]$Exe, [string]$Out, [string]$Prefix, [string]$Variant, [string]$Positions = "")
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

$automation = [System.Windows.Automation.AutomationElement]
$text = [System.Windows.Automation.ControlType]::Text
$flagFilter = { param($current, $rect) $current.ControlType -eq [System.Windows.Automation.ControlType]::Image -and
    $rect.Width -ge 19 -and $rect.Width -le 23 -and $rect.Height -ge 13 -and $rect.Height -le 17 -and $rect.Y -lt 36 }

function Finite($rect) { return -not $rect.IsEmpty -and -not [double]::IsInfinity($rect.X) }

# Tells whether the language list is open by the rows that UI Automation finds.
function ListOpen {
    return @(ListElements | Where-Object { $_.Current.Name -eq "Deutsch" -or $_.Current.Name -eq "Polski" }).Count -gt 0
}

function TabTitles {
    $titles = @(ListElements | Where-Object { $rect = $_.Current.BoundingRectangle; (Finite $rect) -and
        $_.Current.ControlType -eq $text -and $rect.Y -lt 36 -and $_.Current.Name -and $_.Current.Name -ne "?" -and
        $rect.X -lt 900 } | Sort-Object { $_.Current.BoundingRectangle.X } | ForEach-Object { "'$($_.Current.Name)'" })
    return "$($titles.Count) [$($titles -join ', ')]"
}

function Focused {
    try {
        $focused = $automation::FocusedElement
        if ($null -eq $focused) { return "<none>" }
        $owner = if ($focused.Current.ProcessId -eq $process.Id) { "app" } else { "pid $($focused.Current.ProcessId)" }
        return "$owner $(DescribeElement $focused)"
    } catch { return "<unreadable: $_>" }
}

function Report([string]$label) {
    Say "${label}: list open $(ListOpen); focus $(Focused); tabs $(TabTitles); foreground app $([Native]::GetForegroundWindow() -eq $window)"
}

function Rest { SlideTo $places.status[0] $places.status[1]; Start-Sleep -Milliseconds 800 }

$shot = 0
function Picture([string]$state) { $script:shot++; TakeShot $script:shot $state }

Rest
Report "Start"
Picture "start"
$flag = FindPlace "flag" $flagFilter

switch ($Variant) {
    "flag-twice" {
        foreach ($click in 1, 2, 3) {
            ClickAt $flag
            Start-Sleep -Milliseconds 1200
            Report "After flag click $click, pointer on the flag"
            Picture "flag-click-$click"
        }
        ClickAt @(640, 600)
        Start-Sleep -Milliseconds 1200
        Rest
        Report "After a click on the page"
        Picture "page-click"
    }
    "escape" {
        ClickAt $flag
        Start-Sleep -Milliseconds 1200
        Rest
        Report "After the flag click"
        Picture "opened"
        PressKey 0x1B
        Start-Sleep -Milliseconds 1000
        Report "After Escape"
        Picture "escape"
        PressKey 0x28
        Start-Sleep -Milliseconds 600
        Report "After Down"
        Picture "down"
    }
    "keyboard" {
        $reached = $false
        for ($press = 1; $press -le 25; $press++) {
            PressKey 0x09
            Start-Sleep -Milliseconds 350
            $focused = $null
            try { $focused = $automation::FocusedElement } catch { }
            Say "Tab $press focus $(Focused)"
            if ($focused) {
                $rect = $focused.Current.BoundingRectangle
                if ((Finite $rect) -and $flag[0] -ge $rect.X -and $flag[0] -le $rect.X + $rect.Width -and
                    $flag[1] -ge $rect.Y -and $flag[1] -le $rect.Y + $rect.Height -and $rect.Width -lt 200) {
                    $reached = $true
                    break
                }
            }
        }
        Say "Tab reached the flag button: $reached"
        Picture "tab-focus"
        if ($reached) {
            PressKey 0x20
            Start-Sleep -Milliseconds 1200
            Report "After Space on the flag button"
            Picture "space"
            if (-not (ListOpen)) {
                PressKey 0x0D
                Start-Sleep -Milliseconds 1200
                Report "After Enter on the flag button"
                Picture "enter"
            }
            PressKey 0x28
            Start-Sleep -Milliseconds 500
            Report "After Down"
            Picture "down"
            PressKey 0x09
            Start-Sleep -Milliseconds 500
            Report "After Tab"
            Picture "tab"
            PressKey 0x0D
            Start-Sleep -Milliseconds 1500
            Report "After Enter on the focused row"
            Picture "row-enter"
        }
    }
    "meta" {
        [Native]::keybd_event(0x11, 0, 0, [IntPtr]::Zero)
        [Native]::keybd_event(0x5B, 0, 0, [IntPtr]::Zero)
        PressKey 0x54
        [Native]::keybd_event(0x5B, 0, 2, [IntPtr]::Zero)
        [Native]::keybd_event(0x11, 0, 2, [IntPtr]::Zero)
        Start-Sleep -Milliseconds 1500
        Report "After Ctrl+Win+T"
        Picture "ctrl-win-t"
        Activate
        [Native]::keybd_event(0x11, 0, 0, [IntPtr]::Zero); PressKey 0x54; [Native]::keybd_event(0x11, 0, 2, [IntPtr]::Zero)
        Start-Sleep -Milliseconds 1500
        Report "After Ctrl+T"
        Picture "ctrl-t"
    }
}

if (IsAlive) { Say "The app still runs at the end"; Stop-Process -Id $process.Id -Force }
Start-Sleep -Seconds 1
exit 0
