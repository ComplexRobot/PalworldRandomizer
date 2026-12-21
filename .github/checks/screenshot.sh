# Usage: bash .github/checks/screenshot.sh <file>
# Saves a PNG picture of the whole screen to the file: on Windows through .NET's System.Drawing in PowerShell, on Linux
# from the X server of DISPLAY through xwd and ImageMagick, and on macOS with screencapture.
set -euo pipefail

case "$(uname -s)" in
    MINGW* | MSYS*) powershell -NoProfile -Command "
        Add-Type -AssemblyName System.Windows.Forms, System.Drawing
        \$screen = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
        \$picture = New-Object System.Drawing.Bitmap \$screen.Width, \$screen.Height
        [System.Drawing.Graphics]::FromImage(\$picture).CopyFromScreen(\$screen.Location, [System.Drawing.Point]::Empty,
            \$screen.Size)
        \$picture.Save('$(cygpath -w "$1")', [System.Drawing.Imaging.ImageFormat]::Png)" ;;
    Linux) xwd -root -silent | magick xwd:- "$1" ;;
    Darwin) screencapture -x "$1" ;;
esac
