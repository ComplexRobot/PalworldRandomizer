# Gives the screen of a hosted Windows machine 1920 by 1080 pixels, the size of the app's window and more.
Set-DisplayResolution -Width 1920 -Height 1080 -Force
Start-Sleep -Seconds 2
Get-DisplayResolution
