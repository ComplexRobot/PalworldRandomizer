# Usage: powershell -File probe/hover.ps1 <x> <y>. Throwaway trial for issue 160.
param([int]$X, [int]$Y, [string]$Press)
Add-Type -Namespace Probe -Name Cursor -MemberDefinition @'
[DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
[DllImport("user32.dll")] public static extern void mouse_event(int flags, int x, int y, int data, int extra);
'@
[Probe.Cursor]::SetCursorPos($X, $Y) | Out-Null
if ($Press -eq "down") { [Probe.Cursor]::mouse_event(2, 0, 0, 0, 0) }
if ($Press -eq "up") { [Probe.Cursor]::mouse_event(4, 0, 0, 0, 0) }
