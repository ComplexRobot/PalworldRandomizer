# Usage: powershell -File .github/checks/compare/final.ps1 -Exe <executable> -Out <folder> -Prefix <name>
#   -Session <look, popup, strip or window>
# Throwaway trial for issue 160, never lands. Runs one session of checks on a freshly started app and logs the state
# of the window before and after each action, with a picture of each step.
param([string]$Exe, [string]$Out, [string]$Prefix, [string]$Session)
. "$PSScriptRoot/common.ps1"

# Rests the pointer on the first large button and counts the changed pixels of that button, optionally in the menu
# mode that the Alt key starts, which is then left with Escape and counted again.
function HoverCheck([string]$label, [switch]$MenuMode) {
    Rest
    $large = @(LargeButtons (Snap))[0]
    $box = @(([int]$large.X + 2), ([int]$large.Y + 2), ([int]$large.W - 4), ([int]$large.H - 4))
    $calm = Capture @box
    if ($MenuMode) { PressKey 0x12; Start-Sleep -Milliseconds 400; Say "Alt pressed: menu mode" }
    SlideTo ([int]$large.X + 40) $large.CY 20
    Start-Sleep -Milliseconds 1500
    $hovered = Capture @box
    $edge = @(($box[2] - 15), [int]($box[3] / 2))
    Say "Hover ${label}: changed sampled pixels $(ChangedPixels $calm $hovered), color at the right end $($calm.GetPixel($edge[0], $edge[1]).Name) to $($hovered.GetPixel($edge[0], $edge[1]).Name)"
    Shot "hover-$label"
    if ($MenuMode) {
        PressKey 0x1B
        Start-Sleep -Milliseconds 300
        MoveTo ([int]$large.X + 42) $large.CY
        Start-Sleep -Milliseconds 1200
        $after = Capture @box
        Say "Hover after Escape left the menu mode: changed sampled pixels $(ChangedPixels $calm $after), color at the right end $($after.GetPixel($edge[0], $edge[1]).Name)"
        Shot "hover-after-escape"
    }
    Rest
}

function LookSession {
    Rest
    Report "Start"
    Shot "start"
    HoverCheck "menu-mode" -MenuMode
    HoverCheck "plain"

    $search = SearchBoxOf (Snap)
    ClickAt $search.CX $search.CY
    TypeText "ZZZ"
    Rest
    Report "Search ZZZ, a negative control, search text '$(SearchText)'"
    Shot "search-no-match"
    Chord @(0x11) 0x41
    TypeText "EDIT"
    Rest
    Report "Search EDIT, search text '$(SearchText)'"
    Shot "search-edit"

    $flag = FlagOf (Snap)
    ClickAt $flag.CX $flag.CY
    Start-Sleep -Milliseconds 1000
    Rest
    Report "Language list opened by a click"
    Shot "language"
    PressKey 0x1B
    Start-Sleep -Milliseconds 600
    Report "After Escape"

    Chord @(0x11) 0x54
    Rest
    Report "After Ctrl+T, before the first tab's click"
    Shot "tabs-before-click"
    $first = @(StripTexts (Snap))[0]
    ClickAt $first.CX $first.CY
    Rest
    Report "After the click on the first tab, the search of which holds EDIT"
    Shot "tabs-first-selected"

    $large = @(LargeButtons (Snap))[0]
    ClickAt $large.CX $large.CY
    Rest
    Report "After the click on the only large button left"
    Shot "page"
    $title = TitleRowOf (Snap)
    RightClickAt 24 $title.CY
    Start-Sleep -Milliseconds 1000
    Rest
    Report "After a right click left of the title row, where the back button would be"
    Shot "history"
    PressKey 0x1B

    $strip = StripTexts (Snap)
    MoveTo $strip[0].CX $strip[0].CY
    Start-Sleep -Milliseconds 300
    PressButton 2
    SlideTo ([int](($strip[0].CX + $strip[1].CX) / 2)) $strip[0].CY 20
    Start-Sleep -Milliseconds 700
    Report "Tab held halfway to the next tab's title"
    Shot "drag-halfway"
    SlideTo ($strip[1].CX + 30) $strip[0].CY 10
    Start-Sleep -Milliseconds 700
    Report "Tab held past the next tab's title"
    Shot "drag-past"
    PressButton 4
    Rest
    Report "After the release"
    Shot "drag-released"

    $snap = Snap
    $flag = FlagOf $snap
    $right = (@(StripTexts $snap) + @(CloseButtons $snap) + @(StripGlyphs $snap) | ForEach-Object { $_.X + $_.W } |
        Measure-Object -Maximum).Maximum
    $empty = [int](($right + $flag.X - 10) / 2)
    DoubleClickAt $empty 18
    Start-Sleep -Milliseconds 1500
    Report "After a double click on empty strip space at $empty"
    Shot "maximized"
    DoubleClickAt $empty 14
    Start-Sleep -Milliseconds 1500
    Report "After a second double click there"
    Shot "restored" -WholeScreen
}

function RowStep([string]$label, [byte]$key, [switch]$Shift) {
    if ($Shift) { Chord @(0x10) $key } else { PressKey $key }
    Start-Sleep -Milliseconds 500
    Report $label
}

function PopUpSession {
    Rest
    Report "Start"
    Shot "start"
    $flag = FlagOf (Snap)
    foreach ($click in 1, 2, 3) {
        ClickAt $flag.CX $flag.CY
        Start-Sleep -Milliseconds 1000
        Report "After flag click $click"
        Shot "flag-click-$click"
    }
    PressKey 0x1B
    Start-Sleep -Milliseconds 700
    Report "After Escape"
    Shot "escape"
    PressKey 0x1B
    Start-Sleep -Milliseconds 400
    Report "After a second Escape with no list open, a negative control"
    PressKey 0x20
    Start-Sleep -Milliseconds 1000
    Report "After Space"
    Shot "space"
    RowStep "After Down" 0x28
    Shot "down"
    RowStep "After Tab" 0x09
    Shot "tab"
    RowStep "After Shift+Tab" 0x09 -Shift
    Shot "shift-tab"
    RowStep "After Up" 0x26
    RowStep "After a second Up" 0x26
    Shot "up-twice"
    RowStep "After Down" 0x28
    RowStep "After a second Down" 0x28
    Shot "down-twice"
    PressKey 0x0D
    Start-Sleep -Milliseconds 1200
    Report "After Enter"
    Shot "enter"
    PressKey 0x0D
    Start-Sleep -Milliseconds 1200
    Report "After a second Enter, on the button that has the focus back"
    Shot "enter-again"
    PressKey 0x1B
    Start-Sleep -Milliseconds 600
    Report "After Escape"
    ClickAt $flag.CX $flag.CY
    Start-Sleep -Milliseconds 1000
    Rest
    Report "List opened by a click to see the check mark"
    Shot "reopened"
    $row = @(Snap | Where-Object { $_.Name -eq "Deutsch" }) | Select-Object -First 1
    ClickAt $row.CX $row.CY
    Start-Sleep -Milliseconds 1000
    Rest
    Report "After a click on the row Deutsch"
    Shot "mouse-pick"

    $search = SearchBoxOf (Snap)
    ClickAt $search.CX $search.CY
    TypeText "AB"
    Rest
    Report "Search box clicked and AB typed, search text '$(SearchText)'"
    PressKey 0x1B
    Start-Sleep -Milliseconds 500
    Report "After Escape in the search box with no list open, search text '$(SearchText)'"
    PressKey 0x28
    Start-Sleep -Milliseconds 400
    Report "After Down in the search box with no list open"
    ClickAt $search.CX $search.CY
    PressKey 0x09
    Start-Sleep -Milliseconds 400
    Report "After Tab from the search box with no list open"
    Shot "search-tab"
    ClickAt $search.CX $search.CY
    ClickAt $flag.CX $flag.CY
    Start-Sleep -Milliseconds 1000
    TypeText "Q"
    Start-Sleep -Milliseconds 400
    Report "List opened from the search box and Q typed, search text '$(SearchText)'"
    Shot "typed-with-list-open"
    PressKey 0x1B
    Start-Sleep -Milliseconds 600
    Report "After Escape"
    Shot "escape-from-search"
    TypeText "C"
    Start-Sleep -Milliseconds 400
    Report "After typing C, search text '$(SearchText)'"
}

function TabCount { return @(StripTexts (Snap) | Where-Object { $_.Name -ne "Undo" }).Count }

function StripSession {
    Rest
    Report "Start"
    Shot "start"
    $large = @(LargeButtons (Snap))
    ClickAt $large[0].CX $large[0].CY
    Rest
    Report "First tab given the first large button's page"
    Chord @(0x11) 0x54
    Rest
    $large = @(LargeButtons (Snap))
    ClickAt $large[2].CX $large[2].CY
    Rest
    Report "Second tab opened with Ctrl+T and given the third large button's page"
    $plus = @(StripGlyphs (Snap))[-1]
    ClickAt $plus.CX $plus.CY
    Rest
    Report "After a click on the strip's last symbol, the plus entry"
    Shot "three-tabs"
    Chord @(0x11) 0x09
    Rest
    Report "After Ctrl+Tab from the last tab"
    Shot "ctrl-tab"
    Chord @(0x11) 0x32
    Rest
    Report "After Ctrl+2"
    $first = @(StripTexts (Snap))[0]
    ClickAt $first.CX $first.CY
    Rest
    Report "After a click on the first tab"
    Shot "first-clicked"
    Chord @(0x11) 0x33
    Rest
    Chord @(0x11) 0x57
    Rest
    Report "After Ctrl+3 and Ctrl+W"
    Shot "ctrl-w"
    Chord @(0x11, 0x10) 0x54
    Rest
    Report "After Ctrl+Shift+T"
    Shot "ctrl-shift-t"
    $close = @(CloseButtons (Snap))[1]
    ClickAt $close.CX $close.CY
    Rest
    Report "After a click on the second tab's close button"
    Shot "x-closed"
    $undo = @(StripTexts (Snap) | Where-Object { $_.Name -eq "Undo" }) | Select-Object -First 1
    if ($undo) {
        ClickAt $undo.CX $undo.CY
        Rest
        Report "After a click on the Undo entry"
        Shot "undo-clicked"
    } else {
        Say "No Undo entry in the strip"
    }
    $last = @(StripTexts (Snap) | Where-Object { $_.Name -ne "Undo" })[-1]
    MiddleClickAt $last.CX $last.CY
    Rest
    Report "After a middle click on the last tab"
    Shot "middle-closed"

    $gear = GearOf (Snap)
    ClickAt $gear.CX $gear.CY
    Rest
    Report "After a click on the settings button"
    Shot "settings"
    $first = @(StripTexts (Snap))[0]
    ClickAt $first.CX $first.CY
    Rest
    ClickAt $gear.CX $gear.CY
    Rest
    Report "After the first tab and the settings button again"
    Shot "settings-again"

    for ($added = 1; $added -le 14; $added++) {
        Chord @(0x11) 0x54
        Start-Sleep -Milliseconds 300
    }
    Rest
    Report "After 14 more Ctrl+T"
    Shot "wrapped"
    $snap = Snap
    $flag = FlagOf $snap
    $rightmost = (@(StripTexts $snap) + @(CloseButtons $snap) + @(StripGlyphs $snap) | ForEach-Object { $_.X + $_.W } |
        Measure-Object -Maximum).Maximum
    Say "Strip rows by entry centers: $((@(StripTexts $snap) | ForEach-Object { [int][math]::Floor($_.CY / 36) } | Sort-Object -Unique) -join ','); rightmost entry part ends at $rightmost; flag at $([int]$flag.X); gear at $([int](GearOf $snap).X); title row at $([int](TitleRowOf $snap).Y)"
    [Native]::ShowWindow($window, 3) | Out-Null
    Start-Sleep -Milliseconds 1500
    Rest
    Report "Maximized with many tabs"
    Shot "wrapped-maximized"
    [Native]::ShowWindow($window, 9) | Out-Null
    PlaceWindow
}

function WindowSession {
    Rest
    Report "Start"
    Shot "start"
    $first = @(StripTexts (Snap))[0]
    DoubleClickAt $first.CX $first.CY
    Start-Sleep -Milliseconds 1500
    Report "After a double click on the tab, a negative control"
    Shot "tab-double-click"
    if ([Native]::IsZoomed($window)) { PlaceWindow }
    SlideTo $places.close[0] $places.close[1]
    Start-Sleep -Milliseconds 1200
    Shot "close-hover"
    SlideTo $places.handle[0] $places.handle[1]
    Start-Sleep -Milliseconds 1200
    Shot "handle-hover"
    ClickAt $places.maximize[0] $places.maximize[1]
    Start-Sleep -Milliseconds 1500
    Report "After the maximize button"
    Shot "maximize-button"
    ClickAt $places.restoreMaximized[0] $places.restoreMaximized[1]
    Start-Sleep -Milliseconds 1500
    Report "After the restore button"
    Shot "restore-button" -WholeScreen
    PlaceWindow
    ClickAt $places.minimize[0] $places.minimize[1]
    Start-Sleep -Milliseconds 1500
    Say "Minimized by the minimize button: $([Native]::IsIconic($window))"
    Shot "minimized" -WholeScreen
    [Native]::ShowWindow($window, 9) | Out-Null
    Start-Sleep -Milliseconds 800
    Activate
    PlaceWindow
    SlideTo $places.handle[0] $places.handle[1]
    Start-Sleep -Milliseconds 300
    PressButton 2
    SlideTo ($places.handle[0] + 200) ($places.handle[1] + 120) 20
    Start-Sleep -Milliseconds 700
    Say "Window frame while the move handle is held: $(FrameText)"
    Shot "move-handle" -WholeScreen
    PressButton 4
    Start-Sleep -Milliseconds 700
    Say "Window frame after the release: $(FrameText)"
    PlaceWindow
    Activate
    ClickAt $places.desktop[0] $places.desktop[1]
    Start-Sleep -Milliseconds 1200
    Report "After a click outside the window"
    Shot "inactive"
}

switch ($Session) {
    "look" { LookSession }
    "popup" { PopUpSession }
    "strip" { StripSession }
    "window" { WindowSession }
}
Finish
exit 0
