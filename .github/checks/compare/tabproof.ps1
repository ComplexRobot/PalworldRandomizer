# Usage: powershell -File .github/checks/compare/tabproof.ps1 -Exe <executable> -Out <folder> -Prefix <name>
#   -Variant <plain, popup-before, popup-after or plus> [-Dwell]
# Throwaway trial for issue 160, never lands. Starts the app with an empty settings folder, opens the first large
# button's page in the first tab, opens a second tab as the variant says and then clicks the first tab's title twice,
# logging the pointer place and the title row after the pointer has left. With -Dwell it first rests the pointer on
# the first large button and counts the changed pixels of that button over time.
param([string]$Exe, [string]$Out, [string]$Prefix, [string]$Variant, [switch]$Dwell, [string]$Positions = "")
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
    emptyMaximized = @(760, 14); desktop = @(1600, 900); plus = @(330, 18) }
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
$text = [System.Windows.Automation.ControlType]::Text
$largeFilter = { param($current, $rect) $current.ControlType -eq $button -and $rect.Width -ge 300 -and $rect.Y -ge 80 }
$flagFilter = { param($current, $rect) $current.ControlType -eq [System.Windows.Automation.ControlType]::Image -and
    $rect.Width -ge 19 -and $rect.Width -le 23 -and $rect.Height -ge 13 -and $rect.Height -le 17 -and $rect.Y -lt 36 }
$tabTitleFilter = { param($current, $rect) $current.ControlType -eq $text -and $rect.Y -lt 36 -and
    $current.Name -and $current.Name -ne "?" -and $rect.X -lt 900 }
$plusFilter = { param($current, $rect) $current.ControlType -eq $text -and $rect.Y -lt 36 -and $current.Name -eq "?" -and
    $rect.Width -ge 14 -and $rect.Width -le 18 -and $rect.X -gt 40 -and $rect.X -lt 900 }

# Returns the text of the title row, which names the selected tab's page.
function TitleRow {
    $found = @(ListElements | Where-Object { $_.Current.ControlType -eq $text } | Where-Object {
        $rect = $_.Current.BoundingRectangle
        -not [double]::IsInfinity($rect.X) -and $rect.Y -gt 38 -and $rect.Y -lt 72 -and $rect.X -gt 25 -and
            $rect.X -lt 60 -and $rect.Width -gt 200 })
    if ($found.Count -gt 0) { return $found[0].Current.Name }
    return "<no title row found>"
}

function TabTitles {
    $titles = @(ListElements | Where-Object { $rect = $_.Current.BoundingRectangle; -not [double]::IsInfinity($rect.X) -and
        (& $tabTitleFilter $_.Current $rect) } | Sort-Object { $_.Current.BoundingRectangle.X } |
        ForEach-Object { "'$($_.Current.Name)'@$([int]$_.Current.BoundingRectangle.X)" })
    return ($titles -join ", ")
}

function LargeCount { return @(ListElements | Where-Object { $rect = $_.Current.BoundingRectangle;
    -not [double]::IsInfinity($rect.X) -and (& $largeFilter $_.Current $rect) }).Count }

function Rest { SlideTo $places.status[0] $places.status[1]; Start-Sleep -Milliseconds 1000 }

# Returns a picture of the rectangle as the screen shows it, without the pointer.
function Capture([int]$x, [int]$y, [int]$width, [int]$height) {
    $bitmap = New-Object System.Drawing.Bitmap $width, $height
    [System.Drawing.Graphics]::FromImage($bitmap).CopyFromScreen($x, $y, 0, 0, (New-Object System.Drawing.Size $width, $height))
    return $bitmap
}

function ChangedPixels($first, $second) {
    $changed = 0
    for ($x = 0; $x -lt $first.Width; $x += 2) {
        for ($y = 0; $y -lt $first.Height; $y += 2) {
            if ($first.GetPixel($x, $y).ToArgb() -ne $second.GetPixel($x, $y).ToArgb()) { $changed++ }
        }
    }
    return $changed
}

Rest
TakeShot 1 "start"
$large = FindPlace "large" $largeFilter

if ($Dwell) {
    $box = @(($large[0] - 360), ($large[1] - 33), 720, 66)
    $calm = Capture @box
    $calm.Save((Join-Path $Out "$Prefix-dwell-0-calm.png"), [System.Drawing.Imaging.ImageFormat]::Png)
    SlideTo ($large[0] - 200) $large[1] 25
    $start = Get-Date
    foreach ($wait in @(300, 1000, 3000)) {
        while (((Get-Date) - $start).TotalMilliseconds -lt $wait) { Start-Sleep -Milliseconds 50 }
        if ($wait -eq 3000) { MoveTo ($large[0] - 199) $large[1]; Start-Sleep -Milliseconds 100 }
        $shot = Capture @box
        $shot.Save((Join-Path $Out "$Prefix-dwell-$wait-ms.png"), [System.Drawing.Imaging.ImageFormat]::Png)
        $cursor = CursorPlace
        Say "Dwell $wait ms: pointer at $($cursor.X),$($cursor.Y), changed sampled pixels $(ChangedPixels $calm $shot) of $([int](360 * 33)), color at right end $($calm.GetPixel(700, 33).Name) to $($shot.GetPixel(700, 33).Name)"
    }
    TakeShot 2 "dwell"
    PressButton 2
    Start-Sleep -Milliseconds 800
    $held = Capture @box
    $held.Save((Join-Path $Out "$Prefix-dwell-pressed.png"), [System.Drawing.Imaging.ImageFormat]::Png)
    Say "Held left button on the large button: changed sampled pixels $(ChangedPixels $calm $held), color at right end $($held.GetPixel(700, 33).Name)"
    SlideTo $places.status[0] $places.status[1]
    Start-Sleep -Milliseconds 300
    PressButton 4
    Start-Sleep -Milliseconds 1000
    $left = Capture @box
    Say "After the pointer left: changed sampled pixels $(ChangedPixels $calm $left); title row '$(TitleRow)'"
}

if ($Variant -eq "search") {
    ClickAt (FindPlace "search" { param($current, $rect) $current.ControlType -eq [System.Windows.Automation.ControlType]::Edit -and $rect.Y -ge 60 })
    Start-Sleep -Milliseconds 500
    foreach ($letter in "EDIT".ToCharArray()) { PressKey ([byte][char]$letter) }
    Start-Sleep -Milliseconds 800
    ClickAt (FindPlace "flag" $flagFilter); Start-Sleep -Milliseconds 1200; PressKey 0x1B; Start-Sleep -Milliseconds 700
    Say "Typed EDIT in the first tab's search box, then opened the language list and closed it with Escape"
} else {
    ClickAt $large
}
Rest
Say "After the large button click: title row '$(TitleRow)', large buttons $(LargeCount), tabs $(TabTitles)"

switch ($Variant) {
    "plain" { }
    "popup-before" {
        ClickAt (FindPlace "flag" $flagFilter); Start-Sleep -Milliseconds 1200; PressKey 0x1B; Start-Sleep -Milliseconds 700
        Say "Language list opened and closed with Escape"
    }
}
if ($Variant -eq "plus") {
    ClickAt (FindPlace "plus" $plusFilter -Last)
    Say "Second tab opened with the plus entry"
} else {
    [Native]::keybd_event(0x11, 0, 0, [IntPtr]::Zero); PressKey 0x54; [Native]::keybd_event(0x11, 0, 2, [IntPtr]::Zero)
    Say "Second tab opened with Ctrl+T"
}
Start-Sleep -Milliseconds 1000
if ($Variant -eq "popup-after") {
    ClickAt (FindPlace "flag" $flagFilter); Start-Sleep -Milliseconds 1200; PressKey 0x1B; Start-Sleep -Milliseconds 700
    Say "Language list opened and closed with Escape"
}
Rest
Say "Before the tab clicks: title row '$(TitleRow)', large buttons $(LargeCount), tabs $(TabTitles), foreground app $([Native]::GetForegroundWindow() -eq $window)"
TakeShot 3 "before-click"

foreach ($attempt in 1, 2) {
    $tab = FindPlace "firstTab" $tabTitleFilter
    SlideTo $tab[0] $tab[1]
    Start-Sleep -Milliseconds 300
    $cursor = CursorPlace
    Say "Attempt ${attempt}: pressing at $($cursor.X),$($cursor.Y)"
    PressButton 2; Start-Sleep -Milliseconds 80; PressButton 4
    Start-Sleep -Milliseconds 500
    TakeShot (3 + $attempt * 2 - 1) "click-$attempt-pointer-on-tab"
    Rest
    Say "Attempt ${attempt}: title row after the pointer left '$(TitleRow)', large buttons $(LargeCount), tabs $(TabTitles)"
    TakeShot (3 + $attempt * 2) "click-$attempt-pointer-left"
}

if (IsAlive) { Say "The app still runs at the end"; Stop-Process -Id $process.Id -Force }
Start-Sleep -Seconds 1
exit 0
