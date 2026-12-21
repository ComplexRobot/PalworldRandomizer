# Usage: bash .github/checks/screenshot.sh <PNG file>
# Saves a picture of the whole screen to the file: through System.Drawing in PowerShell on Windows, with ImageMagick's
# import from the X display in DISPLAY on Linux and with screencapture on macOS. Fails when the tool fails.
set -euo pipefail

case "$(uname -s)" in
    MINGW* | MSYS*)
        picture=$(cygpath -w "$1")
        powershell -NoProfile -Command "Add-Type -AssemblyName System.Windows.Forms, System.Drawing;
            \$bounds = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds;
            \$image = New-Object System.Drawing.Bitmap \$bounds.Width, \$bounds.Height;
            [System.Drawing.Graphics]::FromImage(\$image).CopyFromScreen(\$bounds.Location,
                [System.Drawing.Point]::Empty, \$bounds.Size);
            \$image.Save('$picture')"
        ;;
    Linux) import -window root "$1" ;;
    Darwin) screencapture -x "$1" ;;
esac