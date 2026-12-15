# Usage: powershell -File probe/hover.ps1 <x> <y>. Throwaway trial for issue 160.
param([int]$X, [int]$Y)
Add-Type -Namespace Probe -Name Cursor -MemberDefinition @'
[DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
'@
[Probe.Cursor]::SetCursorPos($X, $Y) | Out-Null
