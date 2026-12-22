# Usage: bash .github/checks/wails-trial/speed.sh <Python> [true]
# Measures the starts of the Wails and the Photino host with .NET inside, the Wails host first unless the second
# argument is true, and then those of the other forms.
set -euo pipefail
wails="Wails=.publish/Wails/inside/PalworldRandomizer$EXTENSION"
photino="Photino=.publish/Photino/inside/PalworldRandomizer.Photino$EXTENSION"

if [[ "${2:-}" == true ]]; then
    "$1" -B .github/checks/wails-trial/speed.py 10 "$photino" "$wails"
else
    "$1" -B .github/checks/wails-trial/speed.py 10 "$wails" "$photino"
fi

"$1" -B .github/checks/wails-trial/speed.py 5 \
    "Wails-compressed=.publish/Wails/inside-compressed/PalworldRandomizer$EXTENSION" \
    "Wails-one-file=.publish/Wails/one-file-inside/PalworldRandomizer$EXTENSION" \
    "Wails-one-file-compressed=.publish/Wails/one-file-inside-compressed/PalworldRandomizer$EXTENSION" \
    "Photino-compressed=.publish/Photino/inside-compressed/PalworldRandomizer.Photino$EXTENSION"
