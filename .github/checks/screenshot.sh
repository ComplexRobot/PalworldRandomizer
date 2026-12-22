# Usage: bash .github/checks/screenshot.sh <PNG file>
# Saves a picture of the whole screen to the file: through System.Drawing in PowerShell on Windows, with xwd from the X
# display in DISPLAY and ImageMagick's convert on Linux and with screencapture on macOS. Fails when a tool fails.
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
    Linux) xwd -root -silent | convert xwd:- "png:$1" ;;
    Darwin) screencapture -x "$1" ;;
esac
