# Dot-sourced by final.ps1. Throwaway trial for issue 160, never lands. Starts the app in $Exe with an empty settings
# folder, sets its window to 1280 by 800 at the top left of the screen, brings it to the front and leaves the menu mode
# that the Alt key of that step starts, and holds the helpers that read the window through UI Automation and drive it
# with the mouse and keyboard of Windows.
$ErrorActionPreference = "Continue"
Add-Type -TypeDefinition (Get-Content -Raw "$PSScriptRoot/native.cs.txt")
Add-Type -AssemblyName System.Windows.Forms, System.Drawing, UIAutomationClient, UIAutomationTypes
[Native]::SetProcessDPIAware() | Out-Null
New-Item -ItemType Directory -Force $Out | Out-Null
$log = Join-Path $Out "$Prefix-log.txt"
function Say([string]$line) { $stamped = "$(Get-Date -Format HH:mm:ss.fff) $line"; Write-Host $stamped; Add-Content $log $stamped }

$places = @{ status = @(640, 790); handle = @(1121, 18); minimize = @(1165, 18); maximize = @(1211, 18);
    close = @(1257, 18); restoreMaximized = @(1851, 14); desktop = @(1600, 900) }
$screen = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$automation = [System.Windows.Automation.AutomationElement]

$appData = Join-Path $env:LOCALAPPDATA "Palworld-Randomizer"
Remove-Item -Recurse -Force $appData -ErrorAction SilentlyContinue
Say "Settings folder $appData removed: $(-not (Test-Path $appData))"
$exePath = (Resolve-Path $Exe).Path
$process = Start-Process -FilePath $exePath -WorkingDirectory (Split-Path $exePath) -PassThru `
    -RedirectStandardOutput (Join-Path $Out "$Prefix-stdout.txt") -RedirectStandardError (Join-Path $Out "$Prefix-stderr.txt")
$null = $process.Handle
$window = [IntPtr]::Zero
for ($second = 0; $second -lt 60; $second++) {
    Start-Sleep -Seconds 1
    $process.Refresh()
    if ($process.HasExited) { Say "The app exited with code $($process.ExitCode) after $second seconds"; break }
    if ($process.MainWindowHandle -ne 0 -and $process.MainWindowTitle -like "*Palworld Randomizer*") {
        $window = $process.MainWindowHandle
        Say "Window '$($process.MainWindowTitle)' after $second seconds"
        break
    }
}
if ($window -eq [IntPtr]::Zero) { Say "No window"; exit 1 }
Start-Sleep -Seconds 3

function PlaceWindow {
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
    Say "Window frame $(FrameText)"
}

function FrameText { $frame = [Native]::FrameBounds($window); return "$($frame.Left),$($frame.Top) to $($frame.Right),$($frame.Bottom)" }

function PressKey([byte]$key) {
    [Native]::keybd_event($key, 0, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds 40
    [Native]::keybd_event($key, 0, 2, [IntPtr]::Zero); Start-Sleep -Milliseconds 80
}
function KeyDown([byte]$key) { [Native]::keybd_event($key, 0, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds 30 }
function KeyUp([byte]$key) { [Native]::keybd_event($key, 0, 2, [IntPtr]::Zero); Start-Sleep -Milliseconds 30 }
function Chord([byte[]]$modifiers, [byte]$key) {
    $modifiers | ForEach-Object { KeyDown $_ }
    PressKey $key
    [array]::Reverse($modifiers)
    $modifiers | ForEach-Object { KeyUp $_ }
}
function TypeText([string]$letters) { foreach ($letter in $letters.ToCharArray()) { PressKey ([byte][char]$letter) } }

# Brings the window to the front with the Alt key, which starts the menu mode, and leaves that mode with Escape.
function Activate {
    PressKey 0x12
    [Native]::SetForegroundWindow($window) | Out-Null
    Start-Sleep -Milliseconds 500
    PressKey 0x1B
    Start-Sleep -Milliseconds 300
}

PlaceWindow
Activate
Say "Foreground is the app after the start: $([Native]::GetForegroundWindow() -eq $window)"

function IsAlive {
    $process.Refresh()
    if ($process.HasExited) { Say "The app has exited with code $($process.ExitCode)"; return $false }
    return $true
}

function TopWindows {
    $condition = New-Object System.Windows.Automation.PropertyCondition($automation::ProcessIdProperty, $process.Id)
    return @($automation::RootElement.FindAll([System.Windows.Automation.TreeScope]::Children, $condition))
}

function ListElements {
    foreach ($top in TopWindows) {
        $top
        foreach ($element in $top.FindAll([System.Windows.Automation.TreeScope]::Descendants,
            [System.Windows.Automation.Condition]::TrueCondition)) { $element }
    }
}

function DescribeElement($element) {
    $current = $element.Current
    $rect = $current.BoundingRectangle
    "{0}`t'{1}'`tid={2}`tclass={3}`tat {4:0},{5:0} size {6:0}x{7:0}" -f ($current.ControlType.ProgrammaticName -replace
        "ControlType.", ""), $current.Name, $current.AutomationId, $current.ClassName, $rect.X, $rect.Y, $rect.Width,
        $rect.Height
}

# Reads every element of the app with finite bounds once, as plain objects.
function Snap {
    return @(ListElements | ForEach-Object {
        try {
            $current = $_.Current
            $rect = $current.BoundingRectangle
            if (-not $rect.IsEmpty -and -not [double]::IsInfinity($rect.X)) {
                [pscustomobject]@{ Type = ($current.ControlType.ProgrammaticName -replace "ControlType.", "");
                    Name = $current.Name; Id = $current.AutomationId; X = $rect.X; Y = $rect.Y; W = $rect.Width;
                    H = $rect.Height; CX = [int]($rect.X + $rect.Width / 2); CY = [int]($rect.Y + $rect.Height / 2);
                    Element = $_ }
            }
        } catch { }
    })
}

function HasLetters([string]$name) { return $name -match "\p{L}" }

function TitleRowOf($snap) {
    return @($snap | Where-Object { $_.Type -eq "Text" -and $_.X -gt 25 -and $_.X -lt 70 -and $_.W -gt 300 -and
        $_.Y -gt 30 -and $_.Y -lt 200 } | Sort-Object Y) | Select-Object -First 1
}

function FlagOf($snap) {
    return @($snap | Where-Object { $_.Type -eq "Image" -and $_.W -ge 19 -and $_.W -le 23 -and $_.H -ge 13 -and
        $_.H -le 17 -and $_.Y -lt 36 -and $_.X -gt 600 }) | Select-Object -First 1
}

function GearOf($snap) {
    $flag = FlagOf $snap
    return @($snap | Where-Object { $_.Type -eq "Button" -and $_.Y -lt 36 -and $_.X -gt ($flag.X + 30) -and
        $_.W -le 50 -and $_.X -lt 1100 } | Sort-Object X) | Select-Object -First 1
}

function StripLimit($snap) { $title = TitleRowOf $snap; if ($title) { return $title.Y - 6 } else { return 36 } }

# The texts of the strip's entries in strip order: by row, then from left to right.
function StripTexts($snap) {
    $limit = StripLimit $snap
    $flag = FlagOf $snap
    return @($snap | Where-Object { $_.Type -eq "Text" -and $_.Y -lt $limit -and (HasLetters $_.Name) -and
        $_.X -lt ($flag.X - 5) } | Sort-Object { [int][math]::Floor($_.CY / 36) }, X)
}

function StripGlyphs($snap) {
    $limit = StripLimit $snap
    $flag = FlagOf $snap
    return @($snap | Where-Object { $_.Type -eq "Text" -and $_.Y -lt $limit -and -not (HasLetters $_.Name) -and
        $_.X -gt 40 -and $_.X -lt ($flag.X - 5) -and $_.W -ge 13 -and $_.W -le 18 } |
        Sort-Object { [int][math]::Floor($_.CY / 36) }, X)
}

function CloseButtons($snap) {
    $limit = StripLimit $snap
    $flag = FlagOf $snap
    return @($snap | Where-Object { $_.Type -eq "Button" -and $_.Y -lt $limit -and $_.W -le 26 -and $_.H -le 26 -and
        $_.X -gt 40 -and $_.X -lt ($flag.X - 5) } | Sort-Object { [int][math]::Floor($_.CY / 36) }, X)
}

function LargeButtons($snap) {
    return @($snap | Where-Object { $_.Type -eq "Button" -and $_.W -ge 300 -and $_.Y -ge 80 } | Sort-Object Y)
}

function SearchBoxOf($snap) { return @($snap | Where-Object { $_.Type -eq "Edit" -and $_.Y -ge 60 }) | Select-Object -First 1 }

function HistoryButtons($snap) {
    $title = TitleRowOf $snap
    if (-not $title) { return @() }
    return @($snap | Where-Object { $_.Type -eq "Button" -and $_.X -lt 90 -and $_.CY -gt ($title.Y - 10) -and
        $_.CY -lt ($title.Y + $title.H + 10) })
}

function SearchText {
    $box = SearchBoxOf (Snap)
    if (-not $box) { return "<no search box>" }
    try {
        return $box.Element.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).Current.Value
    } catch { return "<unreadable: $_>" }
}

# Describes the element with the keyboard focus and the texts inside its bounds.
function FocusText {
    try {
        $focused = $automation::FocusedElement
        if ($null -eq $focused) { return "<none>" }
        if ($focused.Current.ProcessId -ne $process.Id) { return "OTHER PROCESS $($focused.Current.ProcessId) $(DescribeElement $focused)" }
        $rect = $focused.Current.BoundingRectangle
        $inside = @(Snap | Where-Object { $_.Type -eq "Text" -and (HasLetters $_.Name) -and $_.CX -ge $rect.X -and
            $_.CX -le ($rect.X + $rect.Width) -and $_.CY -ge $rect.Y -and $_.CY -le ($rect.Y + $rect.Height) } |
            ForEach-Object { $_.Name })
        $words = if ($rect.Width -lt 900) { " texts [$($inside -join ' | ')]" } else { "" }
        return "$(DescribeElement $focused)$words"
    } catch { return "<unreadable: $_>" }
}

function State {
    $snap = Snap
    $title = TitleRowOf $snap
    $strip = (StripTexts $snap | ForEach-Object { "'$($_.Name)'@$([int]$_.X),$([int]$_.Y)" }) -join ", "
    $popUps = @($snap | Where-Object { $_.Type -eq "Window" -and $_.W -lt 1200 }).Count
    $rows = @($snap | Where-Object { $_.Name -eq "Deutsch" }).Count -gt 0
    return "pop-up windows $popUps; language rows shown $rows; focus $(FocusText); title row '$($title.Name)'; strip [$strip]; " +
        "large buttons $(@(LargeButtons $snap).Count); history buttons $(@(HistoryButtons $snap).Count); " +
        "maximized $([Native]::IsZoomed($window)); foreground app $([Native]::GetForegroundWindow() -eq $window)"
}

function Report([string]$label) { Say "${label}: $(State)" }

function CursorPlace { $point = New-Object Native+Point; [Native]::GetCursorPos([ref]$point) | Out-Null; return $point }

$shotNumber = 0
# Saves a picture of the window, or of the screen when asked or when the window fills it, with the pointer drawn in.
function Shot([string]$state, [switch]$WholeScreen) {
    $script:shotNumber++
    $alive = IsAlive
    if ($WholeScreen -or -not $alive -or [Native]::IsZoomed($window) -or [Native]::IsIconic($window)) {
        $bounds = $screen
    } else {
        $frame = [Native]::FrameBounds($window)
        $bounds = New-Object System.Drawing.Rectangle $frame.Left, $frame.Top, ($frame.Right - $frame.Left),
            ($frame.Bottom - $frame.Top)
    }
    $name = "{0}-{1:00}-{2}" -f $Prefix, $script:shotNumber, $state
    $bitmap = New-Object System.Drawing.Bitmap $bounds.Width, $bounds.Height
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $graphics.CopyFromScreen($bounds.Location, [System.Drawing.Point]::Empty, $bounds.Size)
    $cursor = CursorPlace
    [System.Windows.Forms.Cursors]::Arrow.Draw($graphics, (New-Object System.Drawing.Rectangle ($cursor.X - $bounds.X),
        ($cursor.Y - $bounds.Y), 32, 32))
    $bitmap.Save((Join-Path $Out "$name.png"), [System.Drawing.Imaging.ImageFormat]::Png)
    Say "Picture $name.png, pointer at $($cursor.X),$($cursor.Y)"
    if ($alive) {
        ListElements | ForEach-Object { try { DescribeElement $_ } catch { "unreadable element" } } |
            Set-Content (Join-Path $Out "$name.txt")
    }
}

function Capture([int]$x, [int]$y, [int]$width, [int]$height) {
    $bitmap = New-Object System.Drawing.Bitmap $width, $height
    [System.Drawing.Graphics]::FromImage($bitmap).CopyFromScreen($x, $y, 0, 0, (New-Object System.Drawing.Size $width, $height))
    return $bitmap
}

function ChangedPixels($first, $second) {
    $changed = 0
    for ($x = 0; $x -lt $first.Width; $x += 3) {
        for ($y = 0; $y -lt $first.Height; $y += 3) {
            if ($first.GetPixel($x, $y).ToArgb() -ne $second.GetPixel($x, $y).ToArgb()) { $changed++ }
        }
    }
    return $changed
}

function MoveTo([int]$x, [int]$y) {
    [Native]::SetCursorPos($x, $y) | Out-Null
    [Native]::mouse_event(0x8001, [int]($x * 65535 / ($screen.Width - 1)), [int]($y * 65535 / ($screen.Height - 1)), 0,
        [IntPtr]::Zero)
}
function SlideTo([int]$x, [int]$y, [int]$steps = 15) {
    $start = CursorPlace
    for ($step = 1; $step -le $steps; $step++) {
        MoveTo ([int]($start.X + ($x - $start.X) * $step / $steps)) ([int]($start.Y + ($y - $start.Y) * $step / $steps))
        Start-Sleep -Milliseconds 25
    }
}
function PressButton([int]$flag) { [Native]::mouse_event($flag, 0, 0, 0, [IntPtr]::Zero) }
function ClickAt([int]$x, [int]$y) {
    SlideTo $x $y; Start-Sleep -Milliseconds 200
    $cursor = CursorPlace
    Say "Click at $($cursor.X),$($cursor.Y)"
    PressButton 2; Start-Sleep -Milliseconds 80; PressButton 4
}
function RightClickAt([int]$x, [int]$y) {
    SlideTo $x $y; Start-Sleep -Milliseconds 200; Say "Right click at $x,$y"
    PressButton 8; Start-Sleep -Milliseconds 80; PressButton 0x10
}
function MiddleClickAt([int]$x, [int]$y) {
    SlideTo $x $y; Start-Sleep -Milliseconds 200; Say "Middle click at $x,$y"
    PressButton 0x20; Start-Sleep -Milliseconds 80; PressButton 0x40
}
function DoubleClickAt([int]$x, [int]$y) {
    SlideTo $x $y; Start-Sleep -Milliseconds 300; Say "Double click at $x,$y"
    PressButton 2; PressButton 4; Start-Sleep -Milliseconds 60; PressButton 2; PressButton 4
}
function Rest { SlideTo $places.status[0] $places.status[1]; Start-Sleep -Milliseconds 900 }

function Finish {
    if (IsAlive) { Say "The app still runs at the end"; Stop-Process -Id $process.Id -Force }
    Start-Sleep -Seconds 1
    Get-ChildItem -Recurse -File $appData -ErrorAction SilentlyContinue | ForEach-Object {
        Say "App data file $($_.FullName) ($($_.Length) bytes)"
        if ($_.Length -lt 4000) { Get-Content -Raw $_.FullName | ForEach-Object { Say "  $_" } }
    }
}
